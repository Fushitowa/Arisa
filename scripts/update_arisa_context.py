"""Generate copyable Markdown and Word context from project knowledge and Git.

Uses the standard library. The Word template supplies styles and package parts.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
MARKER = "## Git change history"
TEMPLATE = ROOT / "scripts/templates/arisa-context.docx"


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL,
        encoding="utf-8", errors="replace",
    ).strip()


def package_version_at(revision: str) -> str:
    try:
        return json.loads(git("show", f"{revision}:package.json"))["version"]
    except (subprocess.CalledProcessError, KeyError, ValueError):
        return "unversioned"


def history() -> str:
    try:
        package_commits = set(git("log", "--first-parent", "--format=%H", "--", "package.json").splitlines())
        rows = git(
            "log", "--first-parent", "--date=short", "--format=%H%x1f%ad%x1f%s", "--", ".",
            ":(exclude)docs/ARISA_AI_CONTEXT.md", ":(exclude)docs/ARISA_AI_CONTEXT.docx",
        ).splitlines()
        version = package_version_at("HEAD")
        output = [MARKER, "", "First-parent Git history, grouped by the package version at each commit. Commit subjects describe recorded changes."]
        previous = None
        for row in rows:
            commit, date, subject = row.split("\x1f", 2)
            if version != previous:
                output.extend(["", f"### Package version {version}", ""])
                previous = version
            output.append(f"- {date} `{commit[:8]}` — {subject}")
            if commit in package_commits:
                version = package_version_at(commit + "^1")
        return "\n".join(output)
    except (OSError, subprocess.CalledProcessError, ValueError):
        existing = DOCS / "ARISA_AI_CONTEXT.md"
        if existing.exists() and MARKER in existing.read_text(encoding="utf-8"):
            return MARKER + existing.read_text(encoding="utf-8").split(MARKER, 1)[1].strip("\n")
        return MARKER + "\n\nGit history is unavailable in this checkout."


def skill_catalog() -> str:
    lines = ["## Current skill catalog", ""]
    for path in sorted((ROOT / "backend/skills").rglob("SKILL.md")):
        raw = path.read_text(encoding="utf-8")
        fields = dict(re.findall(r"^(name|description):\s*(.+)$", raw.split("---", 2)[1], re.M))
        lines.append(f"- **{fields.get('name', path.parent.name)}** — {fields.get('description', 'Description unavailable.')}")
    return "\n".join(lines)


def api_catalog() -> str:
    source = (ROOT / "backend/main.py").read_text(encoding="utf-8")
    routes = re.findall(r'^@app\.(get|post|put|patch|delete)\("([^"]+)"', source, re.M)
    return "\n".join(["## Current API routes", "", *[f"- `{method.upper()} {path}`" for method, path in routes]])


def make_markdown() -> str:
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    knowledge = (DOCS / "ARISA_KNOWLEDGE.md").read_text(encoding="utf-8").strip()
    return "\n\n".join([
        "# Arisa AI project context",
        f"Current application version: **{version}**. This file is generated from the project knowledge and checkout. Paste it into an AI conversation for project context.",
        knowledge, skill_catalog(), api_catalog(), history(),
    ]) + "\n"


def word_paragraph(line: str) -> str:
    style = "Normal"
    if line.startswith("### "):
        style, line = "Heading2", line[4:]
    elif line.startswith("## "):
        style, line = "Heading1", line[3:]
    elif line.startswith("# "):
        style, line = "Title", line[2:]
    elif line.startswith("- "):
        style, line = "ListBullet", line[2:]
    line = line.replace("`", "").replace("**", "")
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>'
            f'<w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>')


def write_word(markdown: str, target: Path) -> None:
    paragraphs = "".join(word_paragraph(line) for line in markdown.splitlines() if line.strip())
    with ZipFile(TEMPLATE) as template, ZipFile(target, "w", compression=ZIP_DEFLATED) as result:
        for member in template.namelist():
            content = template.read(member)
            if member == "word/document.xml":
                xml = content.decode("utf-8")
                pattern = r"(<w:body>).*?(<w:sectPr[ >].*?</w:sectPr>)(</w:body>)"
                xml, count = re.subn(pattern, lambda m: m[1] + paragraphs + m[2] + m[3], xml, flags=re.S)
                if count != 1:
                    raise ValueError("Word template has an unexpected body structure")
                content = xml.encode("utf-8")
            info = ZipInfo(member, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            result.writestr(info, content)


def main() -> None:
    markdown = make_markdown()
    (DOCS / "ARISA_AI_CONTEXT.md").write_text(markdown, encoding="utf-8", newline="\n")
    write_word(markdown, DOCS / "ARISA_AI_CONTEXT.docx")
    print("Updated docs/ARISA_AI_CONTEXT.md and docs/ARISA_AI_CONTEXT.docx")


if __name__ == "__main__":
    main()
