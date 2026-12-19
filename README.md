# TinselCheck ❄

**Check festive messages, links and UPI QR codes before you tap, pay or scan.**

Built for **Winter Hacks 2026** (WeMakeDevs × AWS Builder Center, Bharat Builds Tour, 17–20 December 2026) by **Team Frostbyte**.

Every December brings "Big Christmas Sale", "New Year lucky draw", "free gift card" and "your parcel is on hold, pay ₹25" messages. They copy real brands with lookalike links such as `flipkart-xmas-offer.shop`, and many now carry a QR code that says *scan to receive your gift*. A UPI QR code can only ever **send** money, but most people don't know that.

TinselCheck gives anyone, especially parents and grandparents, a second opinion in plain words, in English or Hindi.

## What it does

| Feature | What you get |
|---|---|
| **Message and link check** | A verdict (Likely scam, Be careful, Looks safe), a 0–100 risk score, every reason in plain words, and what to do next, including where to report a scam in India. |
| **QR code and screenshot check** | Upload a photo or screenshot. TinselCheck finds the QR code, decodes it and shows **who really gets paid and how much**, for example "Scanning this pays ₹499 to santa.gift@ybl, which calls itself Flipkart Rewards". QR codes with web links get the full link check. |
| **UPI link check** | `upi://pay` links inside a message are read the same way. |
| **Scam campaign tracker** | Anyone can report a scam. Reworded copies of the same scam are grouped into one campaign with MinHash word fingerprints, so the "Scams spreading this week" page shows what's going around, and a new check says "reported by others 4 times". |
| **Hindi** | Every verdict, reason and tip switches to Hindi with one tap. |
| **Privacy** | Messages and images are checked in memory and never stored. Only reported scams are kept, with numbers, UPI IDs, emails and link paths masked, and DynamoDB deletes them 30 days after the last report. |

## Where AWS fits

```
Phone or laptop ──▶ Amazon API Gateway ──▶ AWS Lambda (Python 3.12, AWS Chalice app) ──▶ Amazon DynamoDB
                     GET  /                  link + message scanner                       scam campaigns
                     POST /check             UPI QR reader (zxing-cpp)                    (TTL: 30 days)
                     POST /check-image       campaign matcher (MinHash)
                     POST /report            English + Hindi explanations
                     GET  /campaigns
                     GET  /health
```

- **AWS Chalice** (AWS's open-source Python serverless framework) is the app framework. `chalice local` runs everything on your own machine, with campaigns kept in memory.
- **`template.yaml`** is an **AWS SAM** template that creates the Lambda function, the API Gateway routes, the DynamoDB table with time-to-live, and a least-privilege DynamoDB policy. It passes `cfn-lint`.
- **Tests run the Lambda handler with API Gateway events** against a mocked DynamoDB table (moto), so the deployed path is tested, not just the local one.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
chalice local --port 8000
```

Open http://localhost:8000, or call the API:

```bash
curl -X POST localhost:8000/check -H "Content-Type: application/json" \
  -d '{"text": "Congratulations! Approve the collect request and enter your PIN to receive Rs 5000", "lang": "hi"}'
```

Deploy to your own AWS account with the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html):

```bash
sam build && sam deploy --guided
```

The stack prints `AppUrl`. We built and tested everything locally during the hackathon. The template is linted and the handler is tested with API Gateway events, but we haven't deployed it to a live AWS account.

## Tests

```bash
python -m pytest -q      # 24 tests: scanner, UPI and QR reader, campaigns (memory + DynamoDB), API, Lambda handler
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

Each warning has a weight. The weights add up to a 0–100 risk score. Registrable domains come from the Public Suffix List (bundled with `tldextract`, used offline), and real brand websites in `chalicelib/brands.py` are recognised, so genuine order updates are left alone.

## Project layout

```
app.py                  Chalice routes
template.yaml           AWS SAM template (Lambda, API Gateway, DynamoDB)
chalicelib/scanner.py   link and message checks, scoring
chalicelib/upi.py       UPI payment request reader
chalicelib/qr.py        QR code finder for photos and screenshots
chalicelib/campaigns.py MinHash campaign grouping, DynamoDB and in-memory stores
chalicelib/i18n.py      English and Hindi text for every warning
chalicelib/ui.html      the web page
tests/                  24 tests
```

## Limits

- It never opens links, so it can't see where a shortened link really goes.
- It's rule based, so a brand-new trick can get past it. Each rule is easy to read and extend in `chalicelib/scanner.py`.
- A brand-new scam needs a few reports before it shows up as spreading.

## What's next

- Share-to-check from WhatsApp and SMS.
- Assamese, Bengali and Tamil explanations.
- Let a family member get an alert when a parent checks a likely scam (Amazon SNS).

## Built with

Python, AWS Chalice, AWS Lambda, Amazon API Gateway, Amazon DynamoDB, AWS SAM, zxing-cpp, tldextract. The code was written with Claude (Anthropic) as an AI coding assistant.

## License

MIT, see [LICENSE](LICENSE).
