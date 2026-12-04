"""Discovery, metadata validation, and runtime registration of prompt skills."""

from __future__ import annotations

import os
import json
import tempfile
import unittest
from pathlib import Path

_bootstrap_dir = tempfile.TemporaryDirectory(prefix="arisa-skill-loader-bootstrap-")
os.environ["DATABASE_PATH"] = str(Path(_bootstrap_dir.name) / "bootstrap.sqlite3")
os.environ.setdefault("GROQ_API_KEY", "test-key-only")
import main as backend  # noqa: E402
from skill_loader import SkillValidationError, discover_skills, load_skill  # noqa: E402


class SkillLoaderTests(unittest.TestCase):
    def test_all_six_project_skills_have_valid_metadata_and_instructions(self):
        expected = {
            "desktop-app-launcher", "computer-use", "screen-perception",
            "web-browser", "text-editor", "spotify-controller",
        }
        self.assertEqual(set(backend.COMPUTER_SKILLS), expected)
        for name, skill in backend.COMPUTER_SKILLS.items():
            with self.subTest(skill=name):
                self.assertEqual(skill.name, name)
                self.assertTrue(skill.description)
                self.assertTrue(skill.activation)
                self.assertRegex(skill.instructions, r"(?m)^#\s+\S")
                self.assertNotIn("---", skill.instructions[:10])
        health = backend.health()
        self.assertEqual(health["skills_loaded"], sorted(expected))
        self.assertEqual(health["skill_load_errors"], [])

    def test_nested_skills_are_discovered(self):
        with tempfile.TemporaryDirectory(prefix="arisa-nested-skills-") as directory:
            path = Path(directory) / "extensions" / "nested-example" / "SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(
                "---\nname: nested-example\ndescription: A nested example skill.\nactivation: nested example, sample phrase\n---\n\n# Nested Example\n\nInstructions.\n",
                encoding="utf-8",
            )
            skills = discover_skills(Path(directory))
        self.assertEqual(set(skills), {"nested-example"})
        self.assertIn("Instructions.", skills["nested-example"].instructions)
        self.assertEqual(skills["nested-example"].activation, ("nested example", "sample phrase"))

    def test_one_invalid_skill_does_not_prevent_other_skills_from_loading(self):
        with tempfile.TemporaryDirectory(prefix="arisa-invalid-skills-") as directory:
            root = Path(directory)
            good = root / "good-skill" / "SKILL.md"
            good.parent.mkdir()
            good.write_text("---\nname: good-skill\ndescription: Good.\nactivation: good phrase\n---\n# Good\nWorks.\n", encoding="utf-8")
            bad = root / "bad-skill" / "SKILL.md"
            bad.parent.mkdir()
            bad.write_text("---\nname: wrong-name\ndescription: Bad.\n---\n# Bad\nBroken metadata.\n", encoding="utf-8")
            with self.assertLogs("skill_loader", level="ERROR"):
                skills = discover_skills(root)
        self.assertEqual(set(skills), {"good-skill"})

    def test_malformed_metadata_and_missing_sections_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="arisa-invalid-skill-file-") as directory:
            skill_dir = Path(directory) / "sample-skill"
            skill_dir.mkdir()
            path = skill_dir / "SKILL.md"
            for content in (
                "# Missing metadata\n",
                "---\nname: sample-skill\n---\n# No description\n",
                "---\nname: sample-skill\nname: duplicate\ndescription: Duplicate.\n---\n# Duplicate\n",
                "---\nname: sample-skill\ndescription: Missing heading.\nactivation: sample\n---\nNo heading.\n",
            ):
                path.write_text(content, encoding="utf-8")
                with self.subTest(content=content), self.assertRaises(SkillValidationError):
                    load_skill(path)

    def test_every_skill_instruction_names_real_registered_tools(self):
        computer_names = {item["function"]["name"] for item in backend.COMPUTER_TOOLS}
        desktop_name = backend.DESKTOP_TOOL["function"]["name"]
        tools_by_skill = {
            "desktop-app-launcher": {desktop_name},
            "computer-use": {"observe_screen", "list_windows", "computer_action", desktop_name},
            "screen-perception": {"observe_screen", "list_windows"},
            "web-browser": {"observe_screen", "list_windows", "computer_action", desktop_name},
            "text-editor": {"observe_screen", "computer_action", desktop_name},
            "spotify-controller": {"observe_screen", "list_windows", "computer_action", desktop_name},
        }
        for skill_name, required_tools in tools_by_skill.items():
            with self.subTest(skill=skill_name):
                self.assertTrue(required_tools <= (computer_names | {desktop_name}))
                instructions = backend.COMPUTER_SKILLS[skill_name].instructions
                for tool_name in required_tools:
                    self.assertIn(f"`{tool_name}`", instructions)

    def test_activation_phrases_load_the_matching_domain_skill(self):
        browser = backend.computer_skill_context("Search Google in Chrome.")
        editor = backend.computer_skill_context("Type this paragraph into Notepad.")
        spotify = backend.computer_skill_context("Skip to the next song in Spotify.")
        self.assertIn("# Web Browser", browser)
        self.assertNotIn("# Spotify Controller", browser)
        self.assertIn("# Text Editor", editor)
        self.assertIn("# Spotify Controller", spotify)

    def test_invalid_tool_options_are_rejected_and_screenshot_is_not_in_public_schema(self):
        action_schema = next(item for item in backend.COMPUTER_TOOLS if item["function"]["name"] == "computer_action")
        self.assertNotIn("click_coordinates", action_schema["function"]["parameters"]["properties"]["action"]["enum"])
        observe_schema = next(item for item in backend.COMPUTER_TOOLS if item["function"]["name"] == "observe_screen")
        self.assertNotIn("include_screenshot", observe_schema["function"]["parameters"]["properties"])

        result, image = backend._execute_computer_tool(
            "computer_action", '{"action":"not-a-real-action"}', allow_screenshot=False,
        )
        self.assertIsNone(image)
        self.assertEqual(json.loads(result)["error"], "Unsupported action.")


if __name__ == "__main__":
    unittest.main()
