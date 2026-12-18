# Cold email sequence writer

![cover](assets/cover.png)

Write cold email sequences that get replies and land in the inbox - research the offer and audience, write a 3-4 step sequence with personalised first lines, check every step for spam triggers, links, length, missing call to action and missing opt-out, clean and dedupe the lead list, and mail-merge everything into one CSV ready to import into Instantly, Lemlist, Smartlead, Apollo, Gmail mail-merge or similar. Use for B2B outreach, agency or freelance client hunting, sales prospecting, partnership or link-building outreach. Never sends email itself.

An agent skill in the open **SKILL.md** format. It works with Claude Code, Codex CLI, Cursor, Gemini CLI, VS Code Copilot and other agents that load skills.

## Install

**Claude Code** (personal skills folder):

```bash
git clone https://github.com/HunainDanish/cold-email-sequence.git ~/.claude/skills/cold-email-sequence
```

Windows (PowerShell):

```powershell
git clone https://github.com/HunainDanish/cold-email-sequence.git "$env:USERPROFILE\.claude\skills\cold-email-sequence"
```

Other agents: copy this folder into the agent's skills directory. Then just ask your agent for the task; it loads the skill when it fits.

Also on the Agensi marketplace: https://www.agensi.io/creators/hunain-danish

## What's inside

- `SKILL.md` - the instructions your agent follows
- `scripts/coldmail.py` - lint a sequence for spam/deliverability issues, clean a lead list, mail-merge leads x steps into one CSV (never sends)

## Author

Hunain Danish - Full-stack & AI engineer. [LinkedIn](https://www.linkedin.com/in/hunaindanish) · [Portfolio](https://hunain-danish.vercel.app)

## License

MIT
