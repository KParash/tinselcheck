import boto3
import pytest
from moto import mock_aws

from chalicelib import campaigns
from chalicelib.scanner import analyse

KYC_1 = "Dear customer, your SBI YONO account will be blocked today. Update your KYC immediately: http://sbi-kyc-update.online/login"
KYC_2 = "Dear customer your SBI YONO account will be blocked today! Update your KYC now: http://sbi-kyc-verify.online/login?id=7781"
KYC_3 = "Your SBI account will be blocked. Update KYC at http://sbi-kyc-update.online"
SANTA = "Congratulations! You are the lucky winner of a Santa gift of Rs 5,000. Approve the collect request on your UPI app and enter your PIN to receive it."


def run_reports(store):
    for msg in (KYC_1, KYC_2, KYC_3, SANTA):
        campaigns.report(msg, analyse(msg), store)
    return campaigns.trending(store)


def test_variants_join_one_campaign_in_memory():
    top = run_reports(campaigns.MemoryStore())
    assert [c["reports"] for c in top] == [3, 1]
    assert "7781" not in top[0]["sample"]


def test_redaction_hides_numbers_and_ids():
    red = campaigns.redact("Call 9876543210 or pay santa@ybl at https://x.top/pay?id=12345")
    assert "9876543210" not in red and "santa@ybl" not in red and "12345" not in red


@pytest.fixture
def dynamo_table():
    with mock_aws():
        db = boto3.resource("dynamodb", region_name="ap-south-1")
        db.create_table(TableName="campaigns", KeySchema=[{"AttributeName": "campaign_id", "KeyType": "HASH"}],
                        AttributeDefinitions=[{"AttributeName": "campaign_id", "AttributeType": "S"}],
                        BillingMode="PAY_PER_REQUEST")
        yield db


def test_variants_join_one_campaign_in_dynamodb(dynamo_table):
    store = campaigns.DynamoStore("campaigns", client=dynamo_table)
    top = run_reports(store)
    assert [c["reports"] for c in top] == [3, 1]
    assert campaigns.find_match(KYC_2, store).reports == 3


def test_redaction_defangs_bare_links_and_spaced_numbers():
    red = campaigns.redact("Claim at www.sbi-reward.top/claim or call 987 654 3210")
    assert "www.sbi-reward.top" not in red and "sbi-reward[.]top" in red and "3210" not in red
