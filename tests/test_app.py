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
