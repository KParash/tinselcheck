# TinselCheck: check before you tap

**Team:** Frostbyte (solo)
**Event:** Winter Hacks 2026, Bharat Builds Tour

## The problem

December is when scam messages peak: "Big Christmas Sale", "New Year lucky draw", "free gift card", "your parcel is on hold, pay ₹25". They copy real brands with lookalike links like `flipkart-xmas-offer.shop`, and the UPI collect-request trick fools people into approving a payment they think will pay them. On a phone, in the rush of the season, these are easy to miss. TinselCheck is for anyone who gets these messages, especially parents and grandparents who forward them to the family group.

## What we built

A web app and API. You paste a message or link and get a verdict (Likely scam, Be careful, Looks safe), a 0–100 risk score, every reason in plain words, and what to do next, including how to report it in India (Sanchar Saathi Chakshu, helpline 1930). It checks brand lookalikes, link tricks (shorteners, IP addresses, punycode, cheap domain endings, app downloads, bait words) and message tricks (OTP or PIN requests, pay-to-receive, fake KYC, UPI collect requests, urgency, task jobs). Real brand sites are recognised, so genuine order updates are left alone.

## Where AWS fits

TinselCheck is built with AWS Chalice, AWS's open-source Python serverless framework. It runs on your own machine with `chalice local` (as in the demo). `chalice package` turns it into an AWS SAM template with an AWS Lambda function behind Amazon API Gateway, and `chalice deploy` puts it live in one command. The scanner is dependency-free Python, so the Lambda is small and fast, and it logs only verdicts, never people's messages.

## How we tested it

10 automated tests cover the scanner and the API. It also sorts all 28 festive messages in our own hand-written example set (14 scams, 14 real messages). That set is ours, not a public benchmark.

## AI tools used

The code was written with Claude (Anthropic) as an AI coding assistant.
