# Brief: push, settle F1, and rename trade to sector

Three things. Paul's word, 2026-11-17. Work them in this order.

I read your report `2026-11-17_REPORT_claude_code_capital_probe.md` in full and verified against the repository and the live database. The push, the split by source, Sodium's stored row, the firm record and the 66 accounts all check out. Your 131 is right and my 130 was stale. I should not have put that figure in the brief at all, and that is my mistake.

---

## 1. Push `5b36905`

Approved. Comment only. Push it as a normal fast-forward, no `--force`.

---

## 2. F1: settle whether the capital sentence moved Sodium's code

Approved, with a change to the method.

**One call does not settle it.** If a single call with the capital sentence removed comes back `7561` or `7601`, that still does not separate the capital sentence from the model varying between identical calls. OpenAI documents `seed` as best-effort, which is your own point.

**Run six calls, not one.**

- Three calls on the stored Sodium receipt with the current prompt, capital sentence in.
- Three calls on the same receipt with the capital sentence removed.
- Same receipt, same stored extraction, read-only, nothing written, as before.
- Report all six codes, not a summary of them.

Read it this way:
- The three with the sentence agree with each other, the three without agree with each other, and the two groups differ: the capital sentence moved it.
- Either group disagrees with itself: the model varies, and F1's premise does not hold.

**One cause is already ruled out, and I ruled it out, not you.** You said you had not checked whether the 66 accounts changed since 2026-11-13. `git log --since=2026-11-01 -- worker/categorisation/receipt_accounts.csv` returns nothing. The account list has not changed. Verify that yourself before relying on it.

**Not in scope:** whether Sodium belongs on `7561`. That is Paul's, as the accounting authority.

---

## 3. Item 40: rename the client's trade to sector, pipeline half

Paul's instruction: the word is **sector**, everywhere. Not industry, not trade, not business type.

IntelliBooks Desktop's half has already landed. From that build on, Desktop writes the key `sector` into the client registry and does not write `trade`. It still reads `trade` where it finds it, so nothing is lost in the meantime. The pipeline still reads `trade` only, and that is what this part closes.

### What has to be true when you are done

1. The pipeline reads the client's sector from the key `sector` in the client registry, and falls back to the key `trade` where only that is present.
2. It never writes `trade` back.
3. The name in the pipeline's own code, its database columns, its log fields and its tests is `sector`. That includes the categorisation engine's parameter, which an earlier amendment left as `business_type` on the ground that only the column was being renamed. That ground is gone: Paul wants one word.
4. Any stored column renamed carries a migration that moves existing values across, and the migration is proved by querying the database before and after, not by reading the migration.
5. Nothing in production Python or in tests still says `trade` or `business_type` for this concept, except the one deliberate fallback read in 1.

### Before you change anything

Enumerate it yourself and put the counts in your report:

- occurrences of `trade`, `business_type` and `sector` in production Python, by file;
- the same for tests;
- the same for the database schema and for any JSON the pipeline writes;
- every occurrence of `trade` or `business_type` that is **not** this concept, listed, so it is clear what you are leaving alone.

I have my own counts and I am not giving them to you. A figure handed over and repeated back makes one count look like two. That is the mistake I made with the 130 above.

### Notes

- `config.py` line 634 today reads `record.get("trade") or UNSPECIFIED_TRADE`. I have read that line. Everything else, find yourself.
- All six records in the live client registry carry either `trade: "UNSPECIFIED"` or no key at all, so the migration has nothing to preserve in practice. Verify that before relying on it.
- Red before green. Show the test failing on the old name first.
- Flag, do not fix.
- Build, test and report. Do not push parts 2 or 3 without Paul's word.
