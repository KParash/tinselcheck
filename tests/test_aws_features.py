"""The AWS-backed features, tested against moto's local stand-ins for Amazon SNS, S3,
DynamoDB and Polly, and a botocore Stubber for Amazon Textract."""
import io

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber
from moto import mock_aws
from moto.sns.models import sns_backends
from PIL import Image

from chalicelib import campaigns, cloud, family, forecast, ocr, voice
from chalicelib.card import make_card, render_card
from chalicelib.qr import analyse_image_b64
from chalicelib.scanner import analyse
from tests.test_qr import qr_b64

REGION = "ap-south-1"
SCAM = "Dear customer, your SBI account will be blocked today. Update KYC now: http://sbi-kyc-update.online/login"


@pytest.fixture
def aws(monkeypatch):
    with mock_aws():
        monkeypatch.setenv("AWS_DEFAULT_REGION", REGION)
        cloud.reset_clients()
        yield
        cloud.reset_clients()


def sent(topic_arn):
    return sns_backends["123456789012"][REGION].topics[topic_arn].sent_notifications


# ---------------------------------------------------------------- family alerts
def make_families_table():
    db = boto3.resource("dynamodb")
    db.create_table(TableName="families", BillingMode="PAY_PER_REQUEST",
                    KeySchema=[{"AttributeName": "family_code", "KeyType": "HASH"}],
                    AttributeDefinitions=[{"AttributeName": "family_code", "AttributeType": "S"}])
    return db


def test_family_alert_through_sns_and_dynamodb(aws, monkeypatch):
    db = make_families_table()
    monkeypatch.setenv("FAMILIES_TABLE", "families")
    family.set_circles(family.DynamoCircles("families", resource=db))
    circle = family.create_circle("Maa", "riya.sharma@example.com")
    item = db.Table("families").get_item(Key={"family_code": circle["family_code"]})["Item"]
    assert item["guardian"] == "ri•••@example.com"  # the full address lives only in SNS

    first = family.maybe_alert(circle["family_code"], analyse(SCAM), now=1_000_000)
    again = family.maybe_alert(circle["family_code"], analyse(SCAM), now=1_000_060)
    assert first["sent"] is True and again["sent"] is False  # one alert per 10 minutes
    messages = [m[1] for m in sent(item["topic_arn"])]
    assert any("Maa just checked" in m and "fake KYC warning" in m for m in messages)
    assert not any("sbi-kyc-update" in m for m in messages)  # the message itself is never sent
    family.set_circles(None)


def test_safe_message_sends_no_alert():
    family.set_circles(family.MemoryCircles())
    circle = family.create_circle("Dadaji", "+919876543210")
    assert family.maybe_alert(circle["family_code"], analyse("Your Swiggy order is on the way.")) is None
    family.set_circles(None)


def test_bad_guardian_contact_is_refused():
    with pytest.raises(family.FamilyError):
        family.create_circle("Maa", "9876543210")  # no country code


# ---------------------------------------------------------------- warning cards
def test_card_is_a_png_with_details_masked():
    png = render_card(SCAM + " Call 9876543210", analyse(SCAM, "hi"), "hi")
    img = Image.open(io.BytesIO(png))
    assert img.size == (1080, 1350)


def test_card_goes_to_s3_with_expiring_link(aws, monkeypatch):
    boto3.client("s3").create_bucket(Bucket="cards", CreateBucketConfiguration={"LocationConstraint": REGION})
    monkeypatch.setenv("CARDS_BUCKET", "cards")
    out = make_card(SCAM, analyse(SCAM))
    assert out["stored"] == "s3" and "X-Amz-Expires=3600" in out["url"]
    keys = [o["Key"] for o in boto3.client("s3").list_objects_v2(Bucket="cards")["Contents"]]
    assert len(keys) == 1 and keys[0].startswith("cards/")


# ---------------------------------------------------------------- Amazon Polly
def test_polly_reads_hindi(aws, monkeypatch):
    monkeypatch.setenv("USE_POLLY", "1")
    out = voice.speak("यह धोखा है", "hi")
    assert out["language"] == "hi-IN" and out["audio"].startswith("data:audio/mpeg;base64,")


def test_without_polly_the_page_uses_browser_voice(monkeypatch):
    monkeypatch.delenv("USE_POLLY", raising=False)
    with pytest.raises(voice.VoiceUnavailable):
        voice.speak("hello")


# ---------------------------------------------------------------- Amazon Textract
def test_textract_reads_screenshot_text_and_merges_with_qr(monkeypatch):
    monkeypatch.setenv("USE_TEXTRACT", "1")
    textract = boto3.client("textract", region_name=REGION, aws_access_key_id="x", aws_secret_access_key="x")
    lines = ["Flipkart Santa Rewards", "Congratulations! You are selected for a Christmas gift.",
             "Scan this QR to RECEIVE your gift. Offer valid today only!"]
    with Stubber(textract) as stub:
        stub.add_response("detect_document_text", {"Blocks": [{"BlockType": "LINE", "Text": l} for l in lines]})
        monkeypatch.setattr(cloud, "client", lambda name: textract)
        res = analyse_image_b64(qr_b64("upi://pay?pa=santa.gift@ybl&pn=Flipkart%20Rewards&am=499&tn=Claim%20Xmas%20gift"))
    codes = {r["code"] for r in res["reasons"]}
    assert res["screenshot_text"] is True and res["level"] == "scam"
    assert {"upi_brand_name", "upi_collect", "urgency"} <= codes  # from the QR and from the words


def test_textract_off_by_default(monkeypatch):
    monkeypatch.delenv("USE_TEXTRACT", raising=False)
    assert ocr.read_text(b"anything") is None


# ---------------------------------------------------------------- daily forecast
def test_forecast_digest_and_sns_publish(aws, monkeypatch):
    store = campaigns.MemoryStore()
    campaigns.set_store(store)
    for msg in (SCAM, SCAM + " today", SCAM + " now"):
        campaigns.report(msg, analyse(msg), store)
    arn = boto3.client("sns").create_topic(Name="tinselcheck-forecast")["TopicArn"]
    monkeypatch.setenv("FORECAST_TOPIC_ARN", arn)
    assert forecast.subscribe("society.secretary@example.com")["confirm_needed"] is True
    assert forecast.handler({}, None) == {"sent": True, "campaigns": 1}
    subject, body = sent(arn)[0][2], sent(arn)[0][1]
    assert "scam forecast" in subject and "Reported 3 times" in body and "3 बार शिकायत" in body
    campaigns.set_store(campaigns.MemoryStore())


def test_textract_failure_still_returns_the_qr_result(monkeypatch):
    monkeypatch.setenv("USE_TEXTRACT", "1")
    def broken(name):
        class C:
            def detect_document_text(self, **kw):
                raise ClientError({"Error": {"Code": "UnsupportedDocumentException"}}, "DetectDocumentText")
        return C()
    monkeypatch.setattr(cloud, "client", broken)
    res = analyse_image_b64(qr_b64("upi://pay?pa=santa.gift@ybl&pn=Flipkart%20Rewards&am=499"))
    assert res["level"] == "scam"


def test_polly_failure_falls_back_to_browser_voice(monkeypatch):
    monkeypatch.setenv("USE_POLLY", "1")
    class C:
        def synthesize_speech(self, **kw):
            raise ClientError({"Error": {"Code": "ThrottlingException"}}, "SynthesizeSpeech")
    monkeypatch.setattr(cloud, "client", lambda name: C())
    with pytest.raises(voice.VoiceUnavailable):
        voice.speak("hello")
