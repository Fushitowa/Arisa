---
name: text-editor
description: Write user-requested text in the registered Notepad application.
activation: notepad, editor, document, text file, write, type, save, letter, program, code
---

# Text Editor

## Purpose

Enter user-provided or user-requested text into the supported Windows Notepad application.

## Activation Conditions

Use for a current request to write or edit text in Notepad, with computer interaction enabled. Do not open or edit a file merely because it is discussed.

## Required Inputs

- The exact content the user wants entered or a clear instruction to draft it.
- A clear destination, such as a new Notepad document or an explicitly named open document.
- A user-directed filename and location when saving is requested.
- For an existing file, the user must open it in Notepad first; the skill does not open arbitrary paths.

## Execution Instructions

1. Open Notepad with `manage_desktop_application` if needed, then inspect it with `observe_screen`.
2. Identify and focus the visible editor control before using `computer_action` action `type_text`.
3. Inspect the result to verify the requested text appeared.
4. Save only when asked, using the normal Save dialog and the user-directed filename and location. Verify the dialog confirms the save.

## Available Tools and Dependencies

- `manage_desktop_application`, `observe_screen`, and `computer_action` are registered in `backend/main.py`.
- Visible control interaction uses Windows UI Automation through `pywinauto`.

## Expected Outputs

Confirm text entry only when it is visible after inspection. Confirm saving only after Notepad reports or displays a completed save.

## Error Handling

If Notepad or its editor control is not available, explain what could not be verified. If the requested operation would replace existing content, ask before proceeding.

## Limitations and Safety

- Do not bulk-select/delete, replace existing content, or overwrite an existing file automatically.
- Do not enter passwords or submit forms. Do not save to an inferred filename or location.

## Examples

- “Write ‘Meeting notes’ in Notepad” → inspect, focus the editor, type the exact text, and verify it is visible.
- “Save this over my existing notes” → ask before replacing the existing file.
