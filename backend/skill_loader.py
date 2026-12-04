"""Discovery and validation for Arisa's prompt-based desktop skills.

The skill format intentionally stays small: a YAML-style front matter block with
scalar ``name`` and ``description`` fields, followed by Markdown instructions.
Execution remains owned by the explicit tool registries in ``main.py``.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


class SkillValidationError(ValueError):
    """Raised when a skill entry point does not follow Arisa's skill format."""


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    activation: tuple[str, ...]
    path: Path
    instructions: str


class SkillRegistry(dict[str, Skill]):
    """Validated skills plus non-fatal load diagnostics for local health checks."""

    def __init__(self):
        super().__init__()
        self.errors: list[dict[str, str]] = []


def _parse_front_matter(raw: str, path: Path) -> tuple[dict[str, str], str, tuple[str, ...]]:
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SkillValidationError("missing opening YAML front matter delimiter")
    try:
        closing = next(index for index, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration as exc:
        raise SkillValidationError("missing closing YAML front matter delimiter") from exc

    metadata: dict[str, str] = {}
    for line_number, line in enumerate(lines[1:closing], 2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[:1].isspace():
            raise SkillValidationError(f"nested YAML fields are not supported (line {line_number})")
        match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):\s*(.*?)\s*", line)
        if not match or not match.group(2):
            raise SkillValidationError(f"expected a non-empty scalar field on line {line_number}")
        key, value = match.groups()
        if key in metadata:
            raise SkillValidationError(f"duplicate metadata field {key!r}")
        if value[:1] in {"[", "{", "|", ">"}:
            raise SkillValidationError(f"metadata field {key!r} must use a plain scalar value")
        if value.startswith(("'", '"')):
            quote = value[0]
            if len(value) < 2 or value[-1] != quote:
                raise SkillValidationError(f"metadata field {key!r} has an unmatched quote")
            value = value[1:-1]
        metadata[key] = value.strip()

    missing = {"name", "description", "activation"} - metadata.keys()
    if missing:
        raise SkillValidationError("missing required metadata: " + ", ".join(sorted(missing)))
    if not re.fullmatch(r"[a-z][a-z0-9-]*", metadata["name"]):
        raise SkillValidationError("name must be a lowercase hyphenated skill ID")
    if metadata["name"] != path.parent.name:
        raise SkillValidationError(
            f"metadata name {metadata['name']!r} does not match directory {path.parent.name!r}"
        )
    if not metadata["description"].strip():
        raise SkillValidationError("description cannot be empty")
    activation = tuple(term.strip().casefold() for term in metadata["activation"].split(",") if term.strip())
    if not activation:
        raise SkillValidationError("activation must contain one or more comma-separated phrases")

    instructions = "\n".join(lines[closing + 1:]).strip()
    if not re.search(r"(?m)^#\s+\S", instructions):
        raise SkillValidationError("instructions need a top-level Markdown heading")
    return metadata, instructions, activation


def load_skill(path: Path) -> Skill:
    """Read and validate one SKILL.md file."""
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise SkillValidationError(f"could not read UTF-8 skill file: {exc}") from exc
    metadata, instructions, activation = _parse_front_matter(raw, path)
    return Skill(
        name=metadata["name"],
        description=metadata["description"],
        activation=activation,
        path=path,
        instructions=instructions,
    )


def discover_skills(directory: Path) -> SkillRegistry:
    """Load valid skills recursively; report each invalid file without stopping discovery."""
    registry = SkillRegistry()
    try:
        paths = sorted(directory.rglob("SKILL.md"))
    except OSError as exc:
        logger.error("Could not scan Arisa skills directory %s: %s", directory, exc)
        registry.errors.append({"skill": directory.name, "error": f"Could not scan skill directory: {exc}"})
        return registry

    for path in paths:
        if not path.is_file():
            continue
        try:
            skill = load_skill(path)
        except SkillValidationError as exc:
            logger.error("Skipping invalid Arisa skill %s: %s", path, exc)
            registry.errors.append({"skill": path.parent.name, "error": str(exc)})
            continue
        if skill.name in registry:
            logger.error(
                "Skipping duplicate Arisa skill ID %r at %s; already loaded from %s",
                skill.name,
                path,
                registry[skill.name].path,
            )
            registry.errors.append({
                "skill": skill.name,
                "error": (
                    "Duplicate skill ID; the first copy at "
                    f"{registry[skill.name].path.relative_to(directory).as_posix()} was loaded."
                ),
            })
            continue
        registry[skill.name] = skill
    return registry
