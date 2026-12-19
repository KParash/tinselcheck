"""Runs the app the way AWS Lambda does: an API Gateway proxy event in, a response out,
with campaigns stored in a (mocked) Amazon DynamoDB table named by CAMPAIGNS_TABLE."""
import json

import boto3
from moto import mock_aws

from app import app
from chalicelib import campaigns


class Ctx:
    function_name = "TinselCheckFunction"
    aws_request_id = "test-request"
    log_stream_name = "test"


def event(method, path, body=None):
    return {
        "resource": path, "path": path, "httpMethod": method,
        "headers": {"Content-Type": "application/json"}, "multiValueHeaders": {},
        "queryStringParameters": None, "multiValueQueryStringParameters": None,
        "pathParameters": None, "stageVariables": None, "isBase64Encoded": False,
        "requestContext": {"resourcePath": path, "httpMethod": method, "path": "/Prod" + path,
                           "stage": "Prod", "requestId": "test-request", "identity": {"sourceIp": "127.0.0.1"}},
        "body": json.dumps(body) if body is not None else None,
    }


def test_lambda_handler_with_dynamodb(monkeypatch):
    with mock_aws():
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
        boto3.client("dynamodb").create_table(
            TableName="tinsel-campaigns", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "campaign_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "campaign_id", "AttributeType": "S"}])
        monkeypatch.setenv("CAMPAIGNS_TABLE", "tinsel-campaigns")
        campaigns.set_store(None)  # pick up the table from the environment, as Lambda would

        msg = "Your SBI account will be blocked today. Update KYC at http://sbi-kyc-update.online"
        out = app(event("POST", "/check", {"text": msg}), Ctx())
        assert out["statusCode"] == 200 and json.loads(out["body"])["level"] == "scam"

        for _ in range(2):
            app(event("POST", "/report", {"text": msg}), Ctx())
        items = boto3.client("dynamodb").scan(TableName="tinsel-campaigns")["Items"]
        assert len(items) == 1 and items[0]["reports"]["N"] == "2" and "expires_at" in items[0]

        top = json.loads(app(event("GET", "/campaigns"), Ctx())["body"])["campaigns"]
        assert top[0]["reports"] == 2
        campaigns.set_store(campaigns.MemoryStore())
