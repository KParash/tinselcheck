"""Daily scam forecast: every morning an Amazon EventBridge schedule runs `handler`, which
sends the week's most-reported scams to everyone subscribed to an Amazon SNS topic
(a college, a housing society, a family). People subscribe with their email from the app.
"""

from __future__ import annotations

import datetime as dt

from . import campaigns, cloud
from .i18n import t

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def build_digest(lang: str = "en", now: int | None = None) -> dict:
    items = campaigns.trending(limit=5, now=now)
    date = dt.datetime.fromtimestamp(now or dt.datetime.now().timestamp(), IST).strftime("%d %b %Y")
    lines = [t("forecast_intro", lang), ""]
    if not items:
        lines.append(t("forecast_none", lang))
    for i, c in enumerate(items, 1):
        lines.append(t("forecast_item", lang, n=i, reports=c["reports"], sample=c["sample"][:160]))
    lines += ["", t("card_tips", lang)]
    return {"subject": t("forecast_subject", lang, date=date), "body": "\n".join(lines), "campaigns": len(items)}


def subscribe(email: str) -> dict:
    email = (email or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1] or len(email) > 254:
        raise ValueError("Please give a valid email address.")
    topic = cloud.env("FORECAST_TOPIC_ARN")
    if topic:
        cloud.client("sns").subscribe(TopicArn=topic, Protocol="email", Endpoint=email)
        return {"subscribed": True, "confirm_needed": True}
    cloud.OUTBOX.add("email", email, "TinselCheck scam forecast", "You'll get the scam forecast every morning.")
    return {"subscribed": True, "confirm_needed": False}


def send() -> dict:
    en, hi = build_digest("en"), build_digest("hi")
    digest = {"subject": en["subject"], "body": en["body"] + "\n\n— हिंदी में —\n\n" + hi["body"],
              "campaigns": en["campaigns"]}
    topic = cloud.env("FORECAST_TOPIC_ARN")
    if topic:
        cloud.client("sns").publish(TopicArn=topic, Subject=digest["subject"][:100], Message=digest["body"])
    else:
        cloud.OUTBOX.add("email", "forecast subscribers", digest["subject"], digest["body"])
    return digest


def handler(event, context):  # AWS Lambda entry point for the EventBridge schedule
    digest = send()
    return {"sent": True, "campaigns": digest["campaigns"]}
