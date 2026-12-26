# Screen Perception

Arisa AI v0.4.1 extends the existing user-reviewed screenshot workflow with structured Windows screen details. Arisa AI v0.4.3 adds a separate, optional one-shot screen analysis path for direct voice requests.

Arisa AI v0.4.2 recognizes natural voice requests such as “Can you see my screen?” as requests for the computer observation flow when computer interaction is enabled.

## User flow

1. In the desktop voice screen, open screenshot review.
2. Capture a local preview. On multi-display systems, choose a display and capture again.
3. Check the displayed image and active-window details.
4. Press **Approve and analyze** to send that reviewed image to the configured vision model.

The review modal does not send an image until the user presses **Approve and analyze**. For voice requests, a separate **Analyze screen when I ask in voice** permission allows Arisa to send one current screenshot to the configured vision model after a direct screen question. It requires computer interaction and screenshot sharing to be enabled. It does not capture continuously, and it is disabled by default. Without it, voice requests can still use the active-window title and accessible controls when available.

## Returned information

- Active window title, process name when available, screen position and dimensions.
- Selected display dimensions and a display list.
- Visible accessible controls exposed by Windows UI Automation, with control type, Automation ID and measured bounds.
- Visible text returned by the vision model, a visual summary and an uncertainty label.

Vision-model OCR text does not contain dependable bounding boxes. UI Automation may not expose all application elements. The vision model may be unavailable for a configured Groq account, in which case analysis returns an actionable provider error. Configure `GROQ_VISION_MODEL` in `backend/.env` to select the provider model, and verify that it accepts image input for the account.

## Implementation

- `backend/computer_use.py` captures the virtual desktop or a selected monitor and reads active-window properties.
- `backend/screen_perception.py` prepares accessible text and parses the model response into OCR, summary and confidence fields.
- `/api/computer/screenshot-preview` performs local capture and returns the image and structured local details.
- `/api/computer/screenshot-share` checks the saved permission and explicit approval, then returns screen analysis.
- The voice computer-use path checks the saved voice screen-analysis permission and captures one image only when the transcribed request directly asks Arisa to identify or describe the current screen. It selects the configured `GROQ_VISION_MODEL` for the image request.
- `src/VoiceMode.jsx` adds display selection and shows window, OCR and UI element results in the existing review modal.

## Verification

Focused automated tests cover visible UI element extraction, vision response parsing and the existing screenshot approval path. Actual screen capture, installed vision-model capability and multi-monitor behavior require a Windows desktop with the relevant settings enabled.
