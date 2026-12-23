"""Shared, user-selectable conversation styles for text and voice."""

STYLES = {
    "balanced": "Be warm, clear and thoughtful. Match the user's level of detail.",
    "concise": "Lead with the answer. Keep routine replies brief and expand when asked.",
    "friendly": "Use a friendly, upbeat conversational style with natural variety. Keep enthusiasm proportionate.",
    "teacher": "Explain clearly in small steps, offer examples when useful and check assumptions.",
}
DEFAULT_STYLE = "balanced"


def style_context(conn) -> str:
    row = conn.execute("SELECT value FROM app_settings WHERE key='personality_style'").fetchone()
    style = row["value"] if row else DEFAULT_STYLE
    return "Conversation style. " + STYLES.get(style, STYLES[DEFAULT_STYLE])
