# Brief: five small flags, one commit each

Written 2026-11-14 by the consultant session, from flags F4, F9, F10 in
`2026-11-14_REPORT_claude_code_receipt_rules_pipeline.md` and I1, I3 in
`2026-11-14_REPORT_claude_code_three_flags.md`.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

**Every location below was read in the code by the consultant session today,
after your reports rather than from them.** Line numbers are given because they
were read; treat them as where it was, not as where it must be.

**One commit per flag, in this order.** They are independent. **If any one of
them turns out to be larger than it looks here, stop that one, flag it, and
carry on with the rest.** That is the point of separating them.

---

## 1. F4, seven literal `"UNSPECIFIED"` strings

Replace each with `config.UNSPECIFIED_TRADE`.

Enumerated from the syntax tree, string constants only, docstrings excluded,
across the production files:

| File | Line | What it is |
| --- | --- | --- |
| `config.py` | 619 | `client_data["trade"] = record.get("trade") or "UNSPECIFIED"` |
| `app.py` | 808 | `.get("trade", "UNSPECIFIED")` |
| `worker\extraction_pipeline.py` | 391 | `business_type=client.get('trade', 'UNSPECIFIED')` |
| `worker\resolution\service.py` | 709 | `entry.get("trade", "UNSPECIFIED")` |
| `retroactive_categorise.py` | 129 | `.get("trade", "UNSPECIFIED")` |
| `probe_extract.py` | 125 | `business_type=client.get("trade", "UNSPECIFIED")` |
| `probe_layer5.py` | 102 | `trade = client.get("trade", "UNSPECIFIED")` |

**`config.py:359` is the constant's own definition and stays.** Your report
says seven files; the count above is seven call sites, with `config.py`
appearing once as a site and once as the definition.

**The two probe scripts are included deliberately**, so a later enumeration
returns one home rather than two.

**A guard on the source**: no literal `"UNSPECIFIED"` outside the definition,
asserted from the syntax tree rather than by grepping, because the word appears
in prose throughout.

---

## 2. F10, a private helper imported across modules

`worker\receipt_rules.py:47` reads
`from worker.supplier_mappings import _on_disk, write_atomically`.

Make it public in `worker\supplier_mappings.py` and update its users. Four
places as read today: the definition at `supplier_mappings.py:116`, its use at
`:132`, the import at `receipt_rules.py:47` and its use at `:206`.

Keep the name's meaning. A rename to something other than `on_disk` is yours to
justify in the report.

---

## 3. F9, `schema_info.py` keeps its own list of tables

It holds eleven table names with descriptions, by hand. Your flag says it had
drifted and no test noticed, and its own comment records being four tables
short until 2026-09-04.

`worker\database\schema.py:397` defines `declared_columns()`.

**Build the table names from `declared_columns()` and keep only the
descriptions by hand**, keyed by table name, which is your own recommendation.

Two things to get right and to say in the report:

1. **A declared table with no description must not pass silently.** Decide what
   it does, say which you chose, and test it.
2. **A described table that is no longer declared must not pass silently
   either**, which is the direction the drift actually went.

`schema_info.py` imports `config` at module scope and that is deliberate, since
it needs `config.DB_PATH`. Leave that alone.

---

## 4. I1, the fourth inline copy of the note reader

In `parse_resolution_note()`'s `values` loop in `worker\resolution\service.py`,
read today at line 597, a branch raises
`f"'values.{name}' must be text, got {type(supplied).__name__}"`, which is the
wording `worker\note_fields.py` now owns.

Replace it with the shared reader, as you recommended, keeping the message
identical. The `values.` prefix is what the reader's `where` argument is for.

**Prove no message changed**, by the same capture you used for H5. Your guard
in `tests\test_note_fields.py` names this branch as its one allowed exception,
so that exception comes out in the same commit.

---

## 5. I3, two docstrings naming a function that is gone

`tests\test_note_requires_receipt_id.py` lines 130 and 148 say `_note_text()`,
which no longer exists. Change both to `note_fields.optional_text()`.

Prose only. No behaviour.

---

# Two flags that are NOT in this brief, and why

**F6, the fixture's firm registry.** Your recommendation is to key the
fixture's firm record `INTELLITAX`. Read today: `tests\live_paths.py`'s
`write_firm_record()` writes `firm_id` `FIRM001`, while
`tests\resolution_fixtures.py` gives `CLIENT001` the firm `INTELLITAX` at line
268 and builds receipts with `firm_id="INTELLITAX"` at line 293. **So the fix
is an identifier change in shared fixtures, and how many tests name either
string has not been enumerated.** It is not in this brief because it is not the
two-line change its description suggests. **If you want it next, say what the
enumeration shows first.**

**F11, the empty `receipt_id:` line.** Confirmed in the code: `app.py:583` and
`app.py:679` write that line for every note, and a rule or mapping note carries
an empty receipt id. Your recommendation was to leave it. **Left, deliberately.**
It is cosmetic and the screen does not read that file.

---

# Evidence expected

- Red before green, with the failing output quoted, for 1 to 4.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. Anything wrong that this brief did not ask about gets
  reported. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering all five parts, to
`2026-11-14_REPORT_claude_code_five_small_flags.md` in the repository root,
uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`.**
