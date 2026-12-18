"""Cold email sequences: lint copy for spam/deliverability problems, clean a lead list,
and mail-merge every lead x step into one CSV you can import into Gmail mail-merge tools,
Instantly, Lemlist, Smartlead, Apollo, etc. This script never sends email.

  lint   sequence.md               score each step (subject, length, links, spam words, CTA, opt-out)
  leads  leads.csv                 validate, dedupe, flag role/free addresses -> leads_clean.csv
  merge  leads.csv sequence.md     -> emails.csv (one row per lead per step) + preview.md

sequence.md: steps separated by a line '---'. Each step starts with:
  Day: 0
  Subject: quick question about {{company}}
then a blank line and the body. Variables: {{first_name}}, {{company|your team}} (fallback after |).
Standard library only.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

SPAM = """free|100% free|risk-free|no cost|guarantee|guaranteed|act now|urgent|limited time|once in a lifetime|
winner|congratulations|click here|click below|buy now|order now|special promotion|best price|cheap|cash|
earn money|make money|double your|extra income|no obligation|no strings attached|amazing|incredible deal|
dear friend|this is not spam|unsubscribe now|lowest price|save big|million dollars|100%|exclusive deal|
increase sales|increase traffic|miracle|while supplies last|call now|apply now|sign up free|trial offer|
you have been selected|valued customer|instant|bonus|giveaway""".replace("\n", "")
SPAM_RE = re.compile(r"(?<![a-z])(" + SPAM + r")(?![a-z])", re.I)
ROLE = {"info", "admin", "support", "sales", "contact", "hello", "office", "team", "help", "billing",
        "noreply", "no-reply", "marketing", "jobs", "careers", "hr", "webmaster", "enquiries", "inquiries"}
FREE = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com", "aol.com", "icloud.com",
        "proton.me", "protonmail.com", "gmx.com", "yandex.com", "mail.com"}
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
VAR_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_ ]+?)\s*(?:\|([^}]*))?\}\}")


def norm(k):
    return re.sub(r"[^a-z0-9]+", "_", k.strip().lower()).strip("_")


def read_leads(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("leads file is empty")
    out = []
    for r in rows:
        r = {norm(k): (v or "").strip() for k, v in r.items() if k}
        if "first_name" not in r:
            full = r.get("name") or r.get("full_name") or ""
            if full:
                r["first_name"] = full.split()[0]
        if "email" not in r:
            for k in list(r):
                if "email" in k:
                    r["email"] = r[k]
                    break
        out.append(r)
    return out


def parse_sequence(path):
    text = Path(path).read_text(encoding="utf-8")
    steps = []
    for i, block in enumerate(re.split(r"^\s*---\s*$", text, flags=re.M), 1):
        block = block.strip()
        if not block:
            continue
        day = None
        subject = None
        lines = block.splitlines()
        body_start = 0
        for j, l in enumerate(lines):
            m = re.match(r"^\s*day\s*:\s*(\d+)", l, re.I)
            s = re.match(r"^\s*subject\s*:\s*(.*)$", l, re.I)
            if m:
                day = int(m.group(1))
            elif s:
                subject = s.group(1).strip()
            elif l.strip() == "" and (day is not None or subject is not None):
                body_start = j + 1
                break
            else:
                body_start = j
                break
        body = "\n".join(lines[body_start:]).strip()
        steps.append({"step": len(steps) + 1, "day": day if day is not None else (0 if not steps else steps[-1]["day"] + 3),
                      "subject": subject or "", "body": body})
    if not steps:
        sys.exit("No steps found in the sequence file")
    return steps


def render(tmpl, lead):
    missing = []

    def sub(m):
        key, fb = norm(m.group(1)), m.group(2)
        val = lead.get(key, "")
        if val:
            return val
        if fb is not None:
            return fb.strip()
        missing.append(key)
        return m.group(0)
    return VAR_RE.sub(sub, tmpl), missing


def syllables(word):
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def lint_step(st, is_first):
    issues, score = [], 100
    subj, body = st["subject"], st["body"]
    plain_body = VAR_RE.sub(lambda m: "Name", body)
    words = re.findall(r"[A-Za-z0-9'$%]+", plain_body)
    wc = len(words)

    def hit(points, level, msg):
        nonlocal score
        score -= points
        issues.append((level, msg))

    if is_first:
        if not subj:
            hit(25, "ERROR", "no subject line")
        elif len(subj) > 60:
            hit(10, "WARN", f"subject is {len(subj)} characters; under ~50 reads better on phones")
        if subj and subj.isupper():
            hit(15, "WARN", "subject is ALL CAPS")
        if re.search(r"^(re|fwd?)\s*:", subj, re.I):
            hit(25, "ERROR", "fake 'Re:'/'Fwd:' on a first email is deceptive and hurts trust")
    if wc > 160:
        hit(15, "WARN", f"body is {wc} words; cold emails that get replies are usually 50-125")
    elif wc < 25:
        hit(5, "INFO", f"body is only {wc} words - make sure it says why you're writing")
    links = re.findall(r"https?://\S+|www\.\S+", body)
    if len(links) > 1:
        hit(12, "WARN", f"{len(links)} links: keep 0-1 in cold emails (links hurt inbox placement)")
    if is_first and links:
        hit(5, "INFO", "a link in the first email lowers deliverability; consider none until they reply")
    if re.search(r"<img|!\[", body, re.I):
        hit(10, "WARN", "images/tracking pixels in cold email hurt deliverability")
    spam = sorted({m.group(1).lower() for m in SPAM_RE.finditer(subj + " " + body)})
    if spam:
        hit(min(30, 6 * len(spam)), "WARN", "spam-trigger words: " + ", ".join(spam))
    caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", subj + " " + body) if w not in {"HTML", "SaaS", "HVAC"}]
    if caps:
        hit(5, "WARN", "ALL-CAPS words: " + ", ".join(sorted(set(caps))[:5]))
    if "!!" in body or body.count("!") > 2:
        hit(5, "WARN", "too many exclamation marks")
    if not VAR_RE.search(subj + body):
        hit(10, "WARN", "no personalisation variables - every lead gets the identical email")
    if "?" not in body:
        hit(8, "WARN", "no question: end with one easy, specific call to action")
    sentences = max(1, len(re.findall(r"[.!?]+", plain_body)))
    if wc:
        fk = 0.39 * wc / sentences + 11.8 * sum(syllables(w) for w in words) / wc - 15.59
        if fk > 9:
            hit(5, "INFO", f"reading grade ~{fk:.0f}: shorter sentences and plainer words read faster")
    if not re.search(r"unsubscribe|opt.?out|not interested|don't want|reply ['\"]?(no|stop)|let me know if.*not", body, re.I):
        level = "WARN" if is_first else "INFO"
        hit(4 if is_first else 0, level, "no opt-out line (e.g. \"Not relevant? Just reply 'no' and I won't follow up.\"); required by many laws")
    me = len(re.findall(r"\b(i|we|our|my|us)\b", plain_body, re.I))
    you = len(re.findall(r"\b(you|your|you're)\b", plain_body, re.I))
    if me > you + 2:
        hit(6, "INFO", f"talks about yourself more than them ('I/we' {me} vs 'you' {you})")
    return max(0, score), issues, wc


def cmd_lint(a):
    steps = parse_sequence(a.sequence)
    total = []
    for st in steps:
        sc, issues, wc = lint_step(st, st["step"] == 1)
        total.append(sc)
        print(f"\nStep {st['step']} (day {st['day']}) - score {sc}/100 - {wc} words")
        print(f"  subject: {st['subject'] or '(same thread)'}")
        for lvl, msg in issues or [("OK", "no problems found")]:
            print(f"  {lvl:5s} {msg}")
    days = [s["day"] for s in steps]
    if days != sorted(days):
        print("\nERROR steps are not in day order")
    print(f"\nSequence: {len(steps)} steps over {days[-1]} days, average score {sum(total) / len(total):.0f}/100")


def check_leads(leads):
    seen, clean, report = set(), [], Counter()
    flagged = []
    for r in leads:
        e = r.get("email", "").lower()
        r["email"] = e
        if not e:
            report["no email"] += 1
            continue
        if not EMAIL_RE.match(e):
            report["invalid email"] += 1
            flagged.append((e, "invalid"))
            continue
        if e in seen:
            report["duplicate"] += 1
            continue
        seen.add(e)
        local, dom = e.split("@", 1)
        notes = []
        if local in ROLE:
            notes.append("role address")
            report["role address"] += 1
        if dom in FREE:
            notes.append("free mailbox")
            report["free mailbox"] += 1
        if not r.get("first_name"):
            notes.append("no first name")
            report["no first name"] += 1
        r["lead_notes"] = "; ".join(notes)
        clean.append(r)
    return clean, report, flagged


def cmd_leads(a):
    leads = read_leads(a.leads)
    clean, report, flagged = check_leads(leads)
    out = Path(a.out or Path(a.leads).with_name(Path(a.leads).stem + "_clean.csv"))
    keys = list(dict.fromkeys(k for r in clean for k in r))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(clean)
    print(f"{len(leads)} rows -> {len(clean)} usable leads -> {out}")
    for k, v in report.most_common():
        print(f"  {k}: {v}")
    for e, why in flagged[:10]:
        print(f"  {why}: {e}")
    print("Note: this checks format only. Verify addresses with a verification service before a large send.")


def cmd_merge(a):
    steps = parse_sequence(a.sequence)
    leads, report, _ = check_leads(read_leads(a.leads))
    rows, skipped = [], []
    for lead in leads:
        out, miss = [], set()
        for st in steps:
            subj, m1 = render(st["subject"], lead)
            body, m2 = render(st["body"], lead)
            miss |= set(m1) | set(m2)
            out.append({"email": lead["email"], "first_name": lead.get("first_name", ""), "company": lead.get("company", ""),
                        "step": st["step"], "send_day": st["day"], "subject": subj, "body": body})
        if miss:
            skipped.append((lead["email"], sorted(miss)))
        else:
            rows.extend(out)
    outp = Path(a.out)
    with open(outp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["email", "first_name", "company", "step", "send_day", "subject", "body"])
        w.writeheader()
        w.writerows(rows)
    prev = outp.with_name("preview.md")
    with open(prev, "w", encoding="utf-8") as f:
        f.write("# Preview (first 3 leads)\n")
        for r in rows[: 3 * len(steps)]:
            f.write(f"\n---\n**To:** {r['email']}  |  step {r['step']}, day {r['send_day']}\n\n**Subject:** {r['subject']}\n\n{r['body']}\n")
    n = len(rows) // len(steps) if steps else 0
    print(f"{n} leads x {len(steps)} steps = {len(rows)} emails -> {outp}  (preview: {prev})")
    if skipped:
        print(f"SKIPPED {len(skipped)} lead(s) with empty variables and no fallback:")
        for e, m in skipped[:10]:
            print(f"  {e}: missing {', '.join(m)}")
        print("  Add a fallback like {{company|your team}} or fill the column.")
    if a.daily_limit and n:
        days = -(-n // a.daily_limit)
        print(f"At {a.daily_limit} new leads/day per inbox this takes {days} day(s) to start everyone.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lint"); p.add_argument("sequence"); p.set_defaults(fn=cmd_lint)
    p = sub.add_parser("leads"); p.add_argument("leads"); p.add_argument("--out"); p.set_defaults(fn=cmd_leads)
    p = sub.add_parser("merge"); p.add_argument("leads"); p.add_argument("sequence"); p.add_argument("--out", default="emails.csv")
    p.add_argument("--daily-limit", type=int, default=30); p.set_defaults(fn=cmd_merge)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
