import json

from chalice.test import Client

from app import app


def test_check_endpoint_returns_verdict():
    with Client(app) as client:
        resp = client.http.post("/check", headers={"Content-Type": "application/json"},
                                body=json.dumps({"text": "Pay Rs 25 delivery fee to release your parcel: http://indiapost.parcel-track.top/pay"}))
        assert resp.status_code == 200
        assert resp.json_body["verdict"] == "Likely scam"


def test_check_endpoint_rejects_empty():
    with Client(app) as client:
        resp = client.http.post("/check", headers={"Content-Type": "application/json"}, body=json.dumps({"text": ""}))
        assert resp.status_code == 400


def test_index_serves_page():
    with Client(app) as client:
        resp = client.http.get("/")
        assert resp.status_code == 200
        assert b"TinselCheck" in resp.body
