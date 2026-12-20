# TinselCheck ❄

**A festive scam shield for families. Check messages, links, screenshots and UPI QR codes before you tap, pay or scan, and let your family watch your back.**

Built for **Winter Hacks 2026** (WeMakeDevs × AWS Builder Center, Bharat Builds Tour, 17–20 December 2026) by **Team Frostbyte**.

Every December brings "Big Christmas Sale", "New Year lucky draw", "free gift card" and "your parcel is on hold, pay ₹25" messages. They copy real brands with lookalike links such as `flipkart-xmas-offer.shop`, and many carry a QR code that says *scan to receive your gift*. A UPI QR code can only ever **send** money, but most people don't know that. Parents and grandparents are targeted most, and they often read Hindi more easily than English.

Scams spread through forwarded messages. TinselCheck uses the same path to spread the warning.

## What it does

| Feature | What you get | AWS |
|---|---|---|
| **Message and link check** | A verdict (Likely scam, Be careful, Looks safe), a 0–100 risk score, every reason in plain words, and what to do next, including where to report a scam in India. | AWS Lambda, Amazon API Gateway |
| **QR code and screenshot check** | Upload a photo or screenshot. TinselCheck decodes the QR code and shows **who really gets paid and how much**, and reads the words in the screenshot too. | Amazon Textract |
| **Family guardian** | A parent adds a son, daughter or friend as guardian. When the parent checks a likely scam, the guardian gets a short alert to call them. The alert names only the kind of scam, never the message, and goes out at most once every 10 minutes. | Amazon SNS (one topic per family), Amazon DynamoDB |
| **Shareable warning card** | One tap turns a scam into a warning picture in Hindi or English for the family or society WhatsApp group. Numbers and IDs are masked and links made unclickable (`hxxp://bad[.]site/…`). | Amazon S3 (7-day expiry, private, time-limited link) |
| **Read aloud** | The verdict, reasons and advice are spoken in Hindi or Indian English. | Amazon Polly (Kajal voice) |
| **Scam campaign tracker** | Reports are grouped into campaigns with MinHash word fingerprints, so reworded copies count as one scam. Checks show "reported by others 4 times", and a page shows what's spreading this week. | Amazon DynamoDB (30-day TTL) |
| **Daily scam forecast** | Every morning, the week's most-reported scams go by email, in English and Hindi, to anyone who signs up: colleges, offices, housing societies. | Amazon EventBridge Scheduler, Amazon SNS |
| **Hindi** | Every verdict, reason, tip, alert and card switches language with one tap. | |

**Privacy:** messages and screenshots are checked in memory and never stored. Only reported scams are kept, as masked samples that expire. Guardians' full contact details live only in their SNS subscription.

## Architecture

```
                                     ┌─────────────────── AWS Lambda (Python 3.12, AWS Chalice app) ───────────────────┐
Phone ──▶ Amazon API Gateway ──────▶ │ scanner · UPI QR reader · campaign matcher · warning cards · English + Hindi     │
          11 routes                  └──┬──────────────┬───────────────┬──────────────┬──────────────┬─────────────────┘
                                        ▼              ▼               ▼              ▼              ▼
                                  DynamoDB         Amazon SNS        Amazon S3     Amazon Polly   Amazon Textract
                              campaigns, family   family alerts,   warning cards   read aloud     screenshot text
                                   circles        forecast email   (7-day expiry)

Amazon EventBridge Scheduler (daily, 9:00 AM IST) ──▶ forecast Lambda ──▶ DynamoDB (read) ──▶ SNS forecast topic
```

Everything is defined in one **AWS SAM** template, [`template.yaml`](template.yaml): two Lambda functions, 11 API routes, two DynamoDB tables, a private encrypted S3 bucket with a lifecycle rule, an SNS topic, a daily schedule, API request throttling, and least-privilege IAM policies. It passes `cfn-lint`.

**AWS Chalice** (AWS's open-source Python serverless framework) is the app framework. Under `chalice local`, with no AWS settings, every AWS feature switches to a local stand-in: alerts and forecast emails go to an on-screen outbox, cards come back inline, and the Listen button uses the browser's own voice. That's how the demo video runs.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
chalice local --port 8000
```

Open http://localhost:8000. Alerts that would go through SNS show up at http://localhost:8000/outbox.

```bash
curl -X POST localhost:8000/check -H "Content-Type: application/json" \
  -d '{"text": "Congratulations! Approve the collect request and enter your PIN to receive Rs 5000", "lang": "hi"}'
```

## Deploy to AWS

```bash
sam build && sam deploy --guided
```

The stack prints `AppUrl`. Pick a Region where Amazon Polly neural voices and Amazon Textract are available. Guardians who sign up by email confirm through SNS's own confirmation email. SMS alerts to Indian numbers need a registered sender (TRAI DLT) before SNS can deliver them.

During the hackathon we had no AWS account to deploy to, so we haven't run it against live AWS services. Every AWS feature is tested against [moto](https://github.com/getmoto/moto)'s local stand-ins for DynamoDB, SNS, S3 and Polly, and a botocore Stubber for Textract. The Lambda handler is tested with API Gateway events, and the template passes cfn-lint.

## Tests

```bash
python -m pytest -q      # 41 tests
python evaluate.py       # runs examples/festive_examples.jsonl
cfn-lint template.yaml   # checks the SAM template
```

`examples/festive_examples.jsonl` holds 28 festive messages we wrote ourselves for testing (14 scams, 14 real ones). TinselCheck sorts all 28 correctly, but these are our own examples, not a public benchmark, and the weights were tuned while writing them.

## How it decides

| Looks at | Examples of what it catches |
|---|---|
| Brand lookalikes | a brand name on someone else's domain (`sbi-kyc-update.online`), swapped letters (`amaz0n`, `swigy`) |
| Link tricks | shorteners, bare IP addresses, `@` in the address, punycode, cheap domain endings, many subdomains, `.apk` downloads, bait words like *claim*, *gift*, *xmas* |
| Message tricks | asks for an OTP, PIN or CVV, "pay ₹49 to claim", fake KYC deadlines, UPI collect or QR "to receive", "you've won", free-gadget bait, urgency, task-job offers |
| UPI payment codes | who gets paid, the preset amount, a payee name that claims a brand on a personal UPI ID, notes like "refund" or "claim gift" |

Each warning has a weight, and the weights add up to a 0–100 risk score. Registrable domains come from the Public Suffix List (bundled with `tldextract`, used offline). Real brand websites listed in `chalicelib/brands.py` are recognised, so genuine order updates are left alone.

## Project layout

```
app.py                   Chalice routes
template.yaml            AWS SAM template
chalicelib/scanner.py    link and message checks, scoring
chalicelib/upi.py        UPI payment request reader
chalicelib/qr.py         QR finder for photos and screenshots, merged with Textract text
chalicelib/ocr.py        Amazon Textract
chalicelib/family.py     family circles and guardian alerts (SNS, DynamoDB)
chalicelib/card.py       warning cards (Pillow, S3)
chalicelib/voice.py      read aloud (Amazon Polly)
chalicelib/campaigns.py  MinHash campaign grouping (DynamoDB)
chalicelib/forecast.py   daily forecast (EventBridge, SNS)
chalicelib/i18n.py       English and Hindi text
chalicelib/ui.html       the web page
tests/                   41 tests
```

## Limits

- It never opens links, so it can't see where a shortened link really goes.
- It's rule based, so a brand-new trick can get past it. Each rule is easy to read and extend in `chalicelib/scanner.py`.
- A new scam needs a few reports before it shows up as spreading.
- Hindi on warning cards needs Pillow with text shaping (libraqm). Without it, cards fall back to English.

## What's next

- Share-to-check straight from WhatsApp and SMS.
- Assamese, Bengali and Tamil.
- Share anonymised campaign trends with cyber crime cells.

## Built with

Python, AWS Chalice, AWS Lambda, Amazon API Gateway, Amazon DynamoDB, Amazon SNS, Amazon S3, Amazon Polly, Amazon Textract, Amazon EventBridge Scheduler, AWS SAM, zxing-cpp, tldextract, Pillow. Fonts: GNU FreeFont (see `chalicelib/fonts/README.md`). The code was written with Claude (Anthropic) as an AI coding assistant.

## License

MIT, see [LICENSE](LICENSE). The bundled fonts keep their own license.
