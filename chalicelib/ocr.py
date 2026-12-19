"""Read the words in a screenshot with Amazon Textract, so a forwarded screenshot of a
scam message gets the same checks as pasted text. Switched on with USE_TEXTRACT=1 (set by
template.yaml). Images are sent to Textract in the request and never stored."""

from __future__ import annotations

from botocore.exceptions import BotoCoreError, ClientError

from . import cloud


def read_text(image: bytes) -> str | None:
    if not cloud.flag("USE_TEXTRACT"):
        return None
    try:
        resp = cloud.client("textract").detect_document_text(Document={"Bytes": image})
    except (BotoCoreError, ClientError):
        return None  # e.g. a format Textract won't take; the QR check still runs
    lines = [b["Text"] for b in resp.get("Blocks", []) if b.get("BlockType") == "LINE" and b.get("Text")]
    return "\n".join(lines) or None
