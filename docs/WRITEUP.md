# TinselCheck: check before you tap, pay or scan

**Team:** Frostbyte (solo)
**Event:** Winter Hacks 2026, Bharat Builds Tour

## The problem

December is when scam messages peak: "Big Christmas Sale", "New Year lucky draw", "free gift card", "your parcel is on hold, pay ₹25". They copy real brands with lookalike links like flipkart-xmas-offer.shop, and more and more carry a QR code that says "scan to receive your gift". A UPI QR code can only send money, never receive it, but many people don't know that, especially parents and grandparents, who often read Hindi more easily than English.

## What we built

TinselCheck is a web app and API that gives a second opinion in plain words, in English or Hindi.

- **Message and link check:** a verdict, a 0–100 risk score, every reason, and what to do next, including how to report a scam in India (Sanchar Saathi Chakshu, helpline 1930).
- **QR code and screenshot check:** it finds the QR code in a photo, decodes it, and shows who really gets paid and how much. In our demo, a "₹5,000 Christmas gift" QR would actually pay ₹499 to a personal UPI ID calling itself Flipkart Rewards.
- **Scam campaign tracker:** people can report scams. MinHash word fingerprints group reworded copies of the same scam into one campaign, so the app shows which scams are spreading this week and tells you when others have reported the message you're checking.
- **Hindi:** every verdict, reason and tip switches language with one tap.
- **Privacy:** messages and images are never stored. Reported scams keep only a masked sample and expire after 30 days.

## Where AWS fits

The app is an AWS Chalice app (AWS's open-source Python serverless framework) that runs as one AWS Lambda function behind Amazon API Gateway, with Amazon DynamoDB storing scam campaigns with a 30-day time-to-live. An AWS SAM template defines the function, six API routes, the table and a least-privilege policy, and passes cfn-lint. Locally it runs with `chalice local`. We built and tested everything locally and haven't deployed it to a live AWS account yet.

## How we tested it

24 automated tests cover the scanner, the UPI and QR reader (with generated QR screenshots), campaign grouping in memory and in DynamoDB (mocked with moto), the API, and the Lambda handler with API Gateway events. It also sorts all 28 messages in our own hand-written festive example set (14 scams, 14 real messages). That set is ours, not a public benchmark.

## AI tools used

The code was written with Claude (Anthropic) as an AI coding assistant.
