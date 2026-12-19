"""TinselCheck: an AWS Chalice app that checks festive messages and links for scam signs.

Run it on your machine with the AWS open-source Chalice CLI:
    chalice local --port 8000
Deploy it to AWS Lambda + Amazon API Gateway (needs an AWS account):
    chalice deploy
"""

import json
import logging
from pathlib import Path

from chalice import Chalice, BadRequestError, Response

from chalicelib.scanner import analyse

app = Chalice(app_name="tinselcheck")
app.log.setLevel(logging.INFO)

_UI = (Path(__file__).parent / "chalicelib" / "ui.html").read_text(encoding="utf-8")
MAX_CHARS = 5000


@app.route("/", methods=["GET"])
def index():
    return Response(body=_UI, status_code=200, headers={"Content-Type": "text/html; charset=utf-8"})


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "service": "tinselcheck"}


@app.route("/check", methods=["POST"], content_types=["application/json"], cors=True)
def check():
    body = app.current_request.json_body or {}
    text = body.get("text", "")
    if not isinstance(text, str) or not text.strip():
        raise BadRequestError("Send JSON like {\"text\": \"your message or link\"}.")
    if len(text) > MAX_CHARS:
        raise BadRequestError(f"Please send at most {MAX_CHARS} characters.")
    result = analyse(text)
    # Log only the verdict, never the message itself, so people's texts stay private.
    app.log.info(json.dumps({"verdict": result.get("verdict"), "risk": result.get("risk"),
                             "links": len(result.get("links", []))}))
    return result
