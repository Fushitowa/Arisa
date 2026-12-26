"""Tests for permission gates and bounded computer-use tool orchestration."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv import dotenv_values

_bootstrap_dir = tempfile.TemporaryDirectory(prefix="arisa-computer-bootstrap-")
_live_api_key = os.getenv("GROQ_API_KEY") or dotenv_values(Path(__file__).resolve().parents[1] / ".env").get("GROQ_API_KEY")
os.environ["DATABASE_PATH"] = str(Path(_bootstrap_dir.name) / "bootstrap.sqlite3")
os.environ["GROQ_API_KEY"] = _live_api_key or "test-key-only"
import main as backend  # noqa: E402
import computer_use  # noqa: E402


def tool_call(name: str, arguments: dict, call_id: str = "call-1"):
    return types.SimpleNamespace(
        id=call_id,
        function=types.SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


def completion(content="", calls=None):
    return types.SimpleNamespace(choices=[types.SimpleNamespace(
        message=types.SimpleNamespace(content=content, tool_calls=calls),
    )])


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        return self.responses.pop(0)


class ComputerUseTests(unittest.TestCase):
    def test_computer_capability_requires_the_app_session_token(self):
        with tempfile.TemporaryDirectory(prefix="arisa-computer-settings-") as directory:
            settings_path = Path(directory) / "settings.json"
            settings_path.write_text(json.dumps({"computerUseEnabled": True, "screenVisionEnabled": False}), encoding="utf-8")
            with patch.dict(os.environ, {"ARISA_COMPUTER_SESSION_TOKEN": "secret", "ARISA_SETTINGS_FILE": str(settings_path)}):
                self.assertFalse(backend._computer_permissions_valid(None, True, False))
                self.assertFalse(backend._computer_permissions_valid("wrong", True, False))
                self.assertTrue(backend._computer_permissions_valid("secret", True, False))
                self.assertFalse(backend._computer_permissions_valid("secret", False, False))
                self.assertFalse(backend._computer_permissions_valid("secret", True, True))
                settings_path.write_text(json.dumps({"computerUseEnabled": True, "screenVisionEnabled": True}), encoding="utf-8")
                self.assertTrue(backend._computer_permissions_valid("secret", True, True))
                settings_path.write_text(json.dumps({"computerUseEnabled": False, "screenVisionEnabled": True}), encoding="utf-8")
                self.assertFalse(backend._computer_permissions_valid("secret", True, True))

    def test_skill_documents_are_loaded_for_the_skill_architecture(self):
        for skill in ("computer-use", "screen-perception", "web-browser", "text-editor", "spotify-controller"):
            with self.subTest(skill=skill):
                self.assertIn(f"# {skill.replace('-', ' ').title()}", backend.COMPUTER_SKILL_INSTRUCTIONS)
        browser_skills = backend.computer_skill_context("Search Google in Chrome")
        self.assertIn("# Web Browser", browser_skills)
        self.assertNotIn("# Spotify Controller", browser_skills)

    def test_computer_action_gate_requires_a_current_request(self):
        allowed = ["Look at my screen", "What is on my display?", "Type a note in Notepad", "Search Google in Chrome"]
        rejected = ["I opened Chrome yesterday", "How do I open Notepad?", "I use Spotify every day", "Don't click anything"]
        for text in allowed:
            with self.subTest(text=text):
                self.assertTrue(backend.computer_action_is_requested(text))
        for text in rejected:
            with self.subTest(text=text):
                self.assertFalse(backend.computer_action_is_requested(text))

    def test_screen_screenshot_is_rejected_without_explicit_vision_permission(self):
        result, image = backend._execute_computer_tool(
            "observe_screen", json.dumps({"include_screenshot": True}), allow_screenshot=False,
        )
        self.assertIsNone(image)
        self.assertIn("review a local preview", json.loads(result)["error"])

    def test_coordinate_click_requires_a_fresh_screenshot(self):
        with patch("computer_use._require_fresh_observation", return_value=object()), patch.dict(
            computer_use._last_observation, {"has_screenshot": False}, clear=False
        ):
            with self.assertRaisesRegex(RuntimeError, "require a screenshot"):
                computer_use.computer_action("click_coordinates", target="100,200")

    def test_automatic_computer_tool_screenshot_is_denied_even_when_persistent_opt_in_is_on(self):
        client = FakeClient([
            completion(calls=[tool_call("observe_screen", {"include_screenshot": True})]),
            completion("Please review and approve a screenshot in Arisa before I analyze it."),
        ])
        with patch("computer_use.observe_screen") as observe:
            reply, _did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Look at my screen."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertIn("review a local preview", client.requests[1]["messages"][-1]["content"])
        self.assertNotIn("image_url", json.dumps(client.requests[1]["messages"]))
        self.assertIn("review and approve", reply)
        observe.assert_not_called()

    def test_screenshot_preview_is_local_and_requires_both_saved_permissions(self):
        with patch.object(backend, "_require_screenshot_permission") as permission, \
                patch("computer_use.observe_screen", return_value={"active_window": "Notepad", "screenshot_data_url": "data:image/jpeg;base64,c2NyZWVu"}) as capture:
            preview = backend.computer_screenshot_preview("secret")
        permission.assert_called_once_with("secret")
        capture.assert_called_once_with(include_screenshot=True)
        self.assertEqual(preview["active_window"], "Notepad")

    def test_screenshot_share_requires_explicit_approval_and_valid_image(self):
        image = "data:image/jpeg;base64,/9j/cGF5bG9hZA=="
        sent = []

        class FakeGroq:
            def __init__(self, **_options):
                self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

            def create(self, **request):
                sent.append(request)
                return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content='{"visible_text":["Save","File name"],"visual_summary":"A Notepad window is visible.","confidence":"high"}'))])

        with patch.object(backend, "_require_screenshot_permission") as permission:
            with self.assertRaises(backend.HTTPException) as rejected:
                backend.computer_screenshot_share(
                    backend.ScreenshotShareRequest(image_data_url=image, approved=False), "secret",
                )
            self.assertEqual(rejected.exception.status_code, 400)
            with self.assertRaises(backend.HTTPException) as malformed:
                backend._validate_approved_screenshot(
                    backend.ScreenshotShareRequest(image_data_url="data:text/plain;base64,/9j/cGF5bG9hZA==", approved=True), "secret",
                )
            self.assertEqual(malformed.exception.status_code, 400)
            with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}), \
                    patch.dict("sys.modules", {"groq": types.SimpleNamespace(Groq=FakeGroq)}), \
                    patch("computer_use.observe_screen", return_value={"active_window": "Notepad", "window": {"title": "Notepad"}, "controls": []}):
                result = backend.computer_screenshot_share(
                    backend.ScreenshotShareRequest(image_data_url=image, approved=True), "secret",
                )
        self.assertEqual(permission.call_count, 3)
        self.assertEqual(sent[0]["messages"][0]["content"][1]["image_url"]["url"], image)
        self.assertTrue(result["shared"])
        self.assertEqual(result["description"], "A Notepad window is visible.")
        self.assertEqual(result["ocr"]["text"], "Save\nFile name")

    def test_tool_loop_observes_before_acting_and_returns_final_model_reply(self):
        client = FakeClient([
            completion(calls=[tool_call("observe_screen", {"include_screenshot": False})]),
            completion(calls=[tool_call("computer_action", {"action": "type_text", "text": "hello"}, "call-2")]),
            completion("I entered the requested text and checked the editor."),
        ])
        with patch("computer_use.observe_screen", return_value={"active_window": "Notepad", "controls": [{"name": "Text Editor"}]}), \
                patch("computer_use.computer_action", return_value={"success": True, "action": "type_text"}) as action:
            reply, did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Type hello into Notepad."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertEqual(reply, "I entered the requested text and checked the editor.")
        self.assertTrue(did_act)
        action.assert_called_once()
        self.assertEqual(len(client.requests), 3)

    def test_screen_perception_skill_lists_windows_when_requested(self):
        client = FakeClient([
            completion(calls=[tool_call("list_windows", {})]),
            completion("A Notepad window is open."),
        ])
        with patch("computer_use.list_windows", return_value={"windows": [{"title": "Notepad", "active": True}]}) as list_windows:
            reply, did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Look at the visible Notepad window."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertFalse(did_act)
        self.assertIn("Notepad", reply)
        list_windows.assert_called_once()

    def test_missing_windows_automation_dependency_returns_a_clear_error(self):
        with patch.object(computer_use.os, "name", "nt"), patch.dict(sys.modules, {"pywinauto": None}):
            with self.assertRaisesRegex(RuntimeError, "UI Automation is not installed"):
                computer_use._windows()

    def test_web_browser_skill_uses_the_registered_url_navigation_action(self):
        client = FakeClient([
            completion(calls=[tool_call("observe_screen", {})]),
            completion(calls=[tool_call("computer_action", {
                "action": "open_url", "text": "https://example.com",
            }, "call-2")]),
            completion("The requested example page is open."),
        ])
        with patch("computer_use.observe_screen", return_value={"active_window": "Google Chrome", "controls": []}), \
                patch("computer_use.computer_action", return_value={"success": True, "action": "open_url"}) as action:
            reply, did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Navigate to https://example.com in Chrome."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertTrue(did_act)
        self.assertIn("example page is open", reply)
        self.assertEqual(action.call_args.args[0], "open_url")
        self.assertEqual(action.call_args.kwargs["text"], "https://example.com")

    def test_spotify_skill_uses_media_controls_only_after_observing_the_app(self):
        client = FakeClient([
            completion(calls=[tool_call("observe_screen", {})]),
            completion(calls=[tool_call("computer_action", {"action": "media_next"}, "call-2")]),
            completion("Spotify moved to the next track."),
        ])
        with patch("computer_use.observe_screen", return_value={"active_window": "Spotify", "controls": []}) as observe, \
                patch("computer_use.computer_action", return_value={"success": True, "action": "media_next"}) as action:
            reply, did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Skip to the next track in Spotify."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertTrue(did_act)
        self.assertIn("next track", reply)
        self.assertEqual(observe.call_count, 2)  # Before and after the action.
        self.assertEqual(action.call_args.args[0], "media_next")

    def test_same_mutating_action_is_not_repeated_within_a_task(self):
        click = tool_call("computer_action", {"action": "click_control", "target": "Play"})
        client = FakeClient([
            completion(calls=[tool_call("observe_screen", {})]),
            completion(calls=[click]),
            completion(calls=[tool_call("computer_action", {"action": "click_control", "target": "Play"}, "call-3")]),
            completion("I tried that control once and will not click it again."),
        ])
        with patch("computer_use.observe_screen", return_value={"active_window": "Spotify", "controls": []}), \
                patch("computer_use.computer_action", return_value={"success": True}) as action:
            reply, did_act = backend.create_computer_assisted_reply(
                client, model="test-model", messages=[{"role": "user", "content": "Click Play in Spotify."}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False,
            )
        self.assertTrue(did_act)
        self.assertIn("will not click it again", reply)
        action.assert_called_once()

    def test_cancelled_task_stops_before_another_model_or_desktop_action(self):
        client = FakeClient([])
        with backend._computer_cancel_lock:
            backend._computer_cancelled_tasks.add("cancel-me")
        reply, did_act = backend.create_computer_assisted_reply(
            client, model="test-model", messages=[{"role": "user", "content": "Search the web for Python."}],
            temperature=0, max_tokens=100, allow_desktop_actions=True,
            allow_computer_use=True, allow_screen_vision=False, task_id="cancel-me",
        )
        self.assertIn("stopped", reply)
        self.assertFalse(did_act)
        self.assertEqual(client.requests, [])


if __name__ == "__main__":
    unittest.main()
