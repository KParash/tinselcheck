"""TinselCheck: checks festive messages, links, screenshots and UPI QR codes for scam signs,
alerts a family guardian, makes shareable warning cards, reads results aloud, and tracks
which scam campaigns are spreading.

Local:   chalice local --port 8000         (AWS features use local stand-ins)
AWS:     sam build && sam deploy --guided  (Lambda, API Gateway, DynamoDB, SNS, S3, Polly,
                                            Textract, EventBridge; see template.yaml)
"""

import json
import logging
from pathlib import Path

from chalice import BadRequestError, Chalice, Response

from chalicelib import campaigns, cloud, family, forecast
from chalicelib.card import make_card
from chalicelib.i18n import LANGS
from chalicelib.voice import VoiceUnavailable, speak
from chalicelib.qr import ImageError, analyse_image_b64
from chalicelib.scanner import analyse

app = Chalice(app_name="tinselcheck")
app.log.setLevel(logging.INFO)
app.api.binary_types = []  # images arrive as base64 inside JSON

_UI = (Path(__file__).parent / "chalicelib" / "ui.html").read_text(encoding="utf-8")
MAX_CHARS = 5000


def _body() -> dict:
    body = app.current_request.json_body
    if not isinstance(body, dict):
        raise BadRequestError("Send a JSON object.")
    return body


def _lang(body: dict) -> str:
    lang = body.get("lang", "en")
    return lang if lang in LANGS else "en"


def _text(body: dict) -> str:
    text = body.get("text", "")
    if not isinstance(text, str) or not text.strip():
        raise BadRequestError('Send JSON like {"text": "your message or link"}.')
    if len(text) > MAX_CHARS:
        raise BadRequestError(f"Please send at most {MAX_CHARS} characters.")
    return text


def _log(kind: str, result: dict) -> None:
    # Log only the outcome, never the message or image, so people's texts stay private.
    app.log.info(json.dumps({"kind": kind, "level": result.get("level"), "risk": result.get("risk")}))


@app.route("/", methods=["GET"])
def index():
    return Response(body=_UI, status_code=200, headers={"Content-Type": "text/html; charset=utf-8"})


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "service": "tinselcheck"}


@app.route("/check", methods=["POST"], content_types=["application/json"], cors=True)
def check():
    body = _body()
    text = _text(body)
    result = analyse(text, _lang(body))
    match = campaigns.find_match(text)
    if match:
        result["campaign"] = {"campaign_id": match.campaign_id, "reports": match.reports,
                              "first_seen": match.first_seen}
    alert = family.maybe_alert(body.get("family_code"), result)
    if alert:
        result["family_alert"] = alert
    _log("text", result)
    return result


@app.route("/check-image", methods=["POST"], content_types=["application/json"], cors=True)
def check_image():
    body = _body()
    image = body.get("image")
    if not isinstance(image, str) or not image:
        raise BadRequestError('Send JSON like {"image": "<base64 PNG or JPG>"}.')
    try:
        result = analyse_image_b64(image, _lang(body))
    except ImageError as exc:
        raise BadRequestError(str(exc))
    if "risk" in result:
        alert = family.maybe_alert(body.get("family_code"), result)
        if alert:
            result["family_alert"] = alert
    _log("image", result)
    return result


@app.route("/family", methods=["POST"], content_types=["application/json"], cors=True)
def create_family():
    body = _body()
    try:
        return family.create_circle(body.get("elder_name", ""), body.get("guardian", ""), _lang(body))
    except family.FamilyError as exc:
        raise BadRequestError(str(exc))


@app.route("/card", methods=["POST"], content_types=["application/json"], cors=True)
def card():
    body = _body()
    text, lang = _text(body), _lang(body)
    result = analyse(text, lang)
    if result["level"] == "safe":
        raise BadRequestError("This message doesn't look like a scam, so there's no warning card to make.")
    return make_card(text, result, lang)


@app.route("/speak", methods=["POST"], content_types=["application/json"], cors=True)
def read_aloud():
    body = _body()
    try:
        return speak(_text(body), _lang(body))
    except VoiceUnavailable as exc:
        return Response(body={"fallback": "browser", "message": str(exc)}, status_code=501)


@app.route("/forecast", methods=["GET"], cors=True)
def forecast_preview():
    params = app.current_request.query_params or {}
    return forecast.build_digest(params.get("lang") if params.get("lang") in LANGS else "en")


@app.route("/forecast/subscribe", methods=["POST"], content_types=["application/json"], cors=True)
def forecast_subscribe():
    try:
        return forecast.subscribe(_body().get("email", ""))
    except ValueError as exc:
        raise BadRequestError(str(exc))


@app.route("/outbox", methods=["GET"])
def outbox():
    """Local demo only: shows the alerts and emails that SNS would have sent."""
    if cloud.env("FAMILIES_TABLE"):
        return Response(body={"message": "Not available on AWS."}, status_code=404)
    return {"messages": cloud.OUTBOX.messages[-10:]}


@app.route("/report", methods=["POST"], content_types=["application/json"], cors=True)
def report():
    body = _body()
    text = _text(body)
    result = analyse(text, "en")
    outcome = campaigns.report(text, result)
    app.log.info(json.dumps({"kind": "report", "new_campaign": outcome["new_campaign"]}))
    return outcome


@app.route("/campaigns", methods=["GET"], cors=True)
def trending():
    params = app.current_request.query_params or {}
    lang = params.get("lang", "en") if params.get("lang") in LANGS else "en"
    from chalicelib.i18n import t
    items = campaigns.trending()
    for item in items:
        item["top_reasons"] = [t(code, lang) for code in item["top_reasons"]]
    return {"campaigns": items, "days": 7}
