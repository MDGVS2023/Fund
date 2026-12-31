# Quant Fund (paper)

A one-person research fund run by scheduled Claude sessions. Six roles find ideas, clean data, test every idea, size every trade and keep the books. Everything runs on a **simulated paper account of $100,000**. No agent ever touches real money.

## Where to look

| you want | open |
|---|---|
| this morning's page | `journal/` (newest file) |
| what every strategy is doing | `pipeline.json` |
| paper positions, fills and equity | `paper/` |
| today's risk numbers | `risk/` (newest file) |
| the evidence for a strategy | `backtests/H-NNN/report.md` |
| every action taken | `log.md` |
| ideas that were retired, and why | `ideas/kill_list.md` |

## What only you do

- **Mark the journal** each day in `score.md`: right, wrong or unclear.
- **Answer OPEN questions** from the journal. Reply in chat, or write the answer in `ideas/owner_notes.md`.
- **Add hunches** to `ideas/owner_notes.md`. The idea hunter turns them into testable rules.
- **Set limits** in `risk/limits.json`. You chose none, so risk is reported and nothing is blocked. To add one, replace a `null` with a fraction, for example `"kill_switch": 0.08` for an 8% drawdown stop. The tools enforce it from the next order.
- **Change the gates** in `gates.json` if you want them stricter or looser.
- **Decide** what happens to a strategy that passes all four gates. The agents stop there.

## How it runs

Three scheduled runs a day, Eastern time. Each one starts fresh, reads `log.md` and `pipeline.json`, and resumes.

- **18:30** after the close: data update, paper fills, new ideas
- **01:00** at night: backtests and risk review
- **06:45** before the open: paper orders, risk report, journal, phone summary

The rules for the runs are in `RUNBOOK.md`. Each role's job is in `agents/`.

## What this is not

- **The backtests flatter.** Free data has no history for companies that were delisted before the fund started, so every test looks better than it would have been. Each report says so.
- **Paper fills flatter too.** Orders fill at the open plus a fixed cost. Real small-cap orders do worse.
- **A strategy that passes every gate is evidence, not a promise.** Most ideas die in testing, and that is the system working.
- It is a research tool, not financial advice.
