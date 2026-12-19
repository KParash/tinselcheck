# TinselCheck ❄

**Is this festive offer a scam? Paste it and find out why.**

Built for **Winter Hacks 2026** (WeMakeDevs × AWS Builder Center, Bharat Builds Tour, 17–20 December 2026) by **Team Frostbyte**.

Every December brings "Big Christmas Sale", "New Year lucky draw" and "free gift card" messages. Many copy real brands with lookalike links such as `flipkart-xmas-offer.shop`, and some use the UPI *collect request* trick, where approving a request you think will pay you actually sends your money out. On a phone these are easy to miss.

TinselCheck reads a message or link and gives:

- a verdict: **Likely scam**, **Be careful** or **Looks safe**, with a 0–100 risk score
- every reason in plain words, marked as coming from the link or the message
- what to do next, including where to report a scam in India

## Where AWS fits

TinselCheck is an **[AWS Chalice](https://github.com/aws/chalice)** app. Chalice is AWS's open-source Python framework for serverless apps.

- `chalice local` runs the whole app, web page and API, on your own machine. This is how the demo runs.
- `chalice package` turns it into an **AWS SAM** template with an **AWS Lambda** function behind **Amazon API Gateway** (plus its IAM role).
- `chalice deploy` puts it live on AWS in one command, with a 128 MB Lambda that fits easily in the free tier.

The scanner itself is plain Python with no outside packages, so the Lambda bundle stays tiny and starts fast. The app logs only the verdict and risk score, never the message, so people's texts stay private.

```
Browser ──▶ Amazon API Gateway ──▶ AWS Lambda (Chalice app)
                                     ├── GET  /        web page
                                     ├── POST /check   {"text": "..."} → verdict, risk, reasons
                                     └── GET  /health
```

## How it decides

| Looks at | Examples of what it catches |
|---|---|
| Brand lookalikes | a brand name on someone else's domain (`sbi-kyc-update.online`), swapped letters (`amaz0n`, `swigy`) |
| Link tricks | link shorteners, bare IP addresses, `@` in the address, punycode, cheap domain endings, many subdomains, `.apk` downloads, bait words like *claim*, *gift*, *xmas* |
| Message tricks | asks for an OTP, PIN or CVV, "pay ₹49 to claim", fake KYC deadlines, UPI collect or QR "to receive", "you've won", free-gadget bait, urgency, task-job offers |

Each signal has a weight. The weights add up and become a 0–100 risk score. Real brand websites (for example `amazon.in`, `flipkart.com`, `irctc.co.in`) are recognised, so real order updates are left alone.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
chalice local --port 8000
```

Open http://localhost:8000, or call the API:

```bash
curl -X POST localhost:8000/check -H "Content-Type: application/json" \
  -d '{"text": "Congratulations! Approve the collect request and enter your PIN to receive Rs 5000"}'
```

Deploy to your own AWS account (needs AWS credentials):

```bash
chalice deploy
```

## Tests

```bash
python -m pytest -q      # 10 tests: scanner and API
python evaluate.py       # runs examples/festive_examples.jsonl
```

`examples/festive_examples.jsonl` holds 28 festive messages that we wrote ourselves for testing (14 scams, 14 real ones). TinselCheck sorts all 28 correctly, but these are our own examples, not a public benchmark, and the weights were tuned while writing them.

## Limits

- It can't see where a shortened link really goes, because it never opens links.
- It's rule based, so a brand-new trick can get past it. Each rule is easy to read and add to in `chalicelib/scanner.py`.
- The brand list covers popular Indian shops, banks, couriers and apps in `chalicelib/brands.py`.

## What's next

- Deploy and share one link with family members who get these messages.
- A share-to-check flow: forward a message from WhatsApp or SMS and get the verdict back.
- Explanations in Hindi and Assamese.

## Built with

Python, AWS Chalice, AWS Lambda, Amazon API Gateway, AWS SAM. The code was written with Claude (Anthropic) as an AI coding assistant.

## License

MIT, see [LICENSE](LICENSE).
