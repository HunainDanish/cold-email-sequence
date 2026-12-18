---
name: cold-email-sequence
description: Write cold email sequences that get replies and land in the inbox - research the offer and audience, write a 3-4 step sequence with personalised first lines, check every step for spam triggers, links, length, missing call to action and missing opt-out, clean and dedupe the lead list, and mail-merge everything into one CSV ready to import into Instantly, Lemlist, Smartlead, Apollo, Gmail mail-merge or similar. Use for B2B outreach, agency or freelance client hunting, sales prospecting, partnership or link-building outreach. Never sends email itself.
---

# Cold email sequence writer

Goal: replies from the right people, without burning the sender's domain. This skill writes, checks
and prepares; **it never sends**. The user sends from their own tool, so they stay in control.

Script: `scripts/coldmail.py` (Python 3.8+, standard library only).

## 1. Brief (ask, don't guess)

- What do they sell, to whom (role + type of company + size), and the one result it gets (with proof:
  a number, a client, a case study)?
- What do they want from the reply: a call, a "yes, send it", a demo, a referral?
- Lead list columns available (first name, company, website, city, a note per lead?).
- Sender country and recipients' country (opt-out rules: CAN-SPAM US, GDPR/PECR UK-EU, CASL Canada
  is stricter - in Canada cold email needs an existing relationship or a published business address
  and a relevant role).

## 2. Write the sequence

Write `sequence.md` - steps separated by `---`, each with `Day:` and (step 1, optional later)
`Subject:`. A blank subject on a later step means "reply in the same thread". Rules that drive replies:

1. **Subject**: 2-5 words, lowercase-looking, specific, like a colleague wrote it (`{{company}} on mobile`,
   `question about your intake form`). No clickbait, no fake `Re:`.
2. **First line is about them**, never "My name is" / "I hope this finds you well". Use a real
   observation: `{{custom_line}}` per lead when the list has one (write those lines from each lead's
   website or profile when the user asks, one specific sentence each, never invented facts).
3. **One problem, one result, one proof**, 50-125 words total. Plain text, no images, 0-1 link
   (none in step 1 is best).
4. **One low-friction ask** as a question: "Want me to send it?" beats "Book a 30-minute call".
5. **Opt-out line**: "Not relevant? Reply 'no' and I won't follow up."
6. Follow-ups (day 3, day 7-8, optionally day 14): shorter, add something new each time (a tip, a
   result, a different angle), last one closes the loop politely. 3-4 steps total.

Give fallbacks for every variable that can be empty: `{{first_name|there}}`, `{{company|your team}}`.

## 3. Check

```
python scripts/coldmail.py lint sequence.md
```
Scores each step 0-100 for: subject length/caps/fake Re:, word count, links, images, spam-trigger
words, ALL CAPS, exclamation marks, no personalisation, no question/CTA, reading grade, no opt-out,
"I/we" vs "you". Fix everything marked ERROR/WARN, aim for 85+ on every step, re-run.

## 4. Leads and merge

```
python scripts/coldmail.py leads leads.csv
python scripts/coldmail.py merge leads.csv sequence.md --out emails.csv --daily-limit 30
```
`leads` validates and dedupes addresses and flags role addresses (info@, sales@), free mailboxes and
missing first names. `merge` writes one row per lead per step (`email, step, send_day, subject, body`)
plus `preview.md`. Leads with an empty variable and no fallback are **skipped and listed**, so nobody
gets "Hi {{first_name}}". Show the user the preview for 2-3 leads before they import.

## 5. Deliverability checklist (tell the user)

- Send from a separate domain (e.g. `getbrand.com`), with SPF, DKIM and DMARC set up, warmed for 2+
  weeks. Never cold email from the main company domain.
- 20-50 new leads per inbox per day; more volume = more inboxes, not more per inbox.
- Verify addresses with a verification service before sending (bounces over ~3% hurt the domain).
- Plain text, no tracking pixels if possible; stop the sequence as soon as someone replies.
- Only email people whose job makes the offer relevant; honour every "no" immediately.

## 6. Deliver

`sequence.md`, the lint scores, `leads_clean.csv`, `emails.csv`, `preview.md`, and the checklist.
Refuse purchased-list blasts to consumers, deceptive claims, and impersonating another company.
