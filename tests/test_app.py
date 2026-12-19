import json

import pytest
from chalice.test import Client

from app import app
from chalicelib import campaigns
from tests.test_qr import qr_b64

H = {"Content-Type": "application/json"}


@pytest.fixture(autouse=True)
def fresh_store():
    campaigns.set_store(campaigns.MemoryStore())


def post(client, path, body):
    return client.http.post(path, headers=H, body=json.dumps(body))


def test_check_endpoint_returns_verdict():
    with Client(app) as c:
        r = post(c, "/check", {"text": "Pay Rs 25 delivery fee to release your parcel: http://indiapost.parcel-track.top/pay"})
        assert r.status_code == 200 and r.json_body["level"] == "scam"


def test_check_in_hindi():
    with Client(app) as c:
        r = post(c, "/check", {"text": "Congratulations, you have won a Christmas lucky draw! Share the OTP to claim it", "lang": "hi"})
        assert r.json_body["verdict"] == "संभावित धोखा"


def test_check_rejects_empty():
    with Client(app) as c:
        assert post(c, "/check", {"text": ""}).status_code == 400


def test_check_image_endpoint():
    with Client(app) as c:
        r = post(c, "/check-image", {"image": qr_b64("upi://pay?pa=9876543210@ybl&pn=Amazon%20Refund&am=1")})
        assert r.status_code == 200 and r.json_body["level"] == "scam"


def test_check_image_rejects_non_image():
    with Client(app) as c:
        assert post(c, "/check-image", {"image": "bm90IGFuIGltYWdl"}).status_code == 400


def test_report_then_trending_then_check_shows_count():
    msg = "Your SBI account will be blocked. Update KYC at http://sbi-kyc-update.online"
    with Client(app) as c:
        post(c, "/report", {"text": msg})
        r = post(c, "/report", {"text": msg + " now"})
        assert r.json_body["reports"] == 2
        top = c.http.get("/campaigns").json_body["campaigns"]
        assert top[0]["reports"] == 2
        assert post(c, "/check", {"text": msg}).json_body["campaign"]["reports"] == 2


def test_index_serves_page():
    with Client(app) as c:
        r = c.http.get("/")
        assert r.status_code == 200 and b"TinselCheck" in r.body


def test_family_alert_card_voice_and_forecast_locally():
    from chalicelib import cloud, family
    family.set_circles(family.MemoryCircles())
    cloud.OUTBOX.messages.clear()
    scam = "Congratulations! You are the lucky winner of a Santa gift. Approve the collect request and enter your PIN to receive it."
    with Client(app) as c:
        fam = post(c, "/family", {"elder_name": "Maa", "guardian": "riya@example.com"}).json_body
        res = post(c, "/check", {"text": scam, "family_code": fam["family_code"]}).json_body
        assert res["family_alert"] == {"sent": True, "guardian": "ri•••@example.com"}
        outbox = c.http.get("/outbox").json_body["messages"]
        assert "Maa just checked" in outbox[-1]["body"]

        card = post(c, "/card", {"text": scam, "lang": "hi"}).json_body
        assert card["url"].startswith("data:image/png;base64,")
        assert post(c, "/card", {"text": "Your Swiggy order is on the way."}).status_code == 400

        assert post(c, "/speak", {"text": "hello"}).status_code == 501  # page falls back to browser voice
        assert "subject" in c.http.get("/forecast?lang=hi").json_body
        assert post(c, "/forecast/subscribe", {"email": "a@example.com"}).json_body["subscribed"] is True
    family.set_circles(None)
