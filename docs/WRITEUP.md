# TinselCheck: a festive scam shield for families

**Team:** Frostbyte (solo)
**Event:** Winter Hacks 2026, Bharat Builds Tour

## The problem

December is when scam messages peak: "Big Christmas Sale", "New Year lucky draw", "free gift card", "your parcel is on hold, pay ₹25". They copy real brands with lookalike links like flipkart-xmas-offer.shop, and more and more carry a QR code that says "scan to receive your gift". A UPI QR code can only send money, never receive it. Parents and grandparents are targeted most, often read Hindi more easily than English, and usually check with nobody before they act.

## What we built

TinselCheck gives a second opinion in plain words, in English or Hindi, and brings the family in.

- **Check anything:** paste a message or link, or upload a screenshot. It decodes QR codes and shows who really gets paid and how much. In our demo, a "₹5,000 Christmas gift" QR would actually pay ₹499 to a personal UPI ID calling itself Flipkart Rewards.
- **Family guardian:** a parent adds a son or daughter. When the parent checks a likely scam, the guardian gets an alert to call them. The alert names only the kind of scam, never the message.
- **Warning cards:** one tap makes a warning picture in Hindi or English to forward to the family WhatsApp group, with numbers masked and links made unclickable. Scams spread by forwarding, so the warning does too.
- **Read aloud:** results are spoken in Hindi or Indian English, for people who find reading hard.
- **Campaign tracker and daily forecast:** reports are grouped into campaigns with MinHash fingerprints, so reworded copies count as one scam. Every morning the week's top scams are emailed to subscribers such as colleges and housing societies.
- **Privacy:** messages and screenshots are never stored. Reported scams keep only masked samples that expire.

## Where AWS fits

TinselCheck is an AWS Chalice app running as AWS Lambda behind Amazon API Gateway. Amazon DynamoDB stores scam campaigns and family circles. Amazon SNS sends guardian alerts (one topic per family) and the forecast. Amazon S3 holds warning cards for 7 days. Amazon Polly reads results aloud, and Amazon Textract reads screenshot text. An Amazon EventBridge schedule runs the daily forecast Lambda. One AWS SAM template defines all of it, and it passes cfn-lint. Locally, `chalice local` runs the whole app with a stand-in for each AWS service.

We had no AWS account during the hackathon, so we haven't deployed it to live AWS yet. Every AWS feature is tested against moto's local stand-ins (and a botocore Stubber for Textract).

## How we tested it

41 automated tests cover the scanner, the UPI and QR reader, campaign grouping, guardian alerts, warning cards, read-aloud, screenshot text, the daily forecast, the API, and the Lambda handler with API Gateway events. It also sorts all 28 messages in our own hand-written festive example set (14 scams, 14 real messages). That set is ours, not a public benchmark.

## AI tools used

The code was written with Claude (Anthropic) as an AI coding assistant.
