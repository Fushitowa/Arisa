"""Bounded document context used by the existing text chat path."""


def recent_document_context(conn) -> str:
    documents = conn.execute(
        "SELECT filename,content FROM documents ORDER BY created_at DESC LIMIT 8"
    ).fetchall()
    if not documents:
        return ""
    excerpts = [f"[{doc['filename']}] {doc['content'][:5000]}" for doc in documents]
    return "Uploaded document excerpts (use only when relevant; cite filenames):\n" + "\n\n".join(excerpts)
