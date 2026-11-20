# Categorisation Engine Guide

**Reconciled with the code on 2026-09-03**, step 10h. Every claim below was checked against
`worker/categorisation/engine.py`, `worker/categorisation/coa.py`, `worker/database/schema.py`,
`worker/database/repository.py` and `import_vendor_csv.py` as they stand on that date. What could
not be reconciled is in **Known conflicts** at the foot, rather than quietly corrected.

The engine assigns a nominal code to a receipt from the supplier name the extraction read. It
tries an exact client mapping first, then an exact firm mapping, then fuzzy matches of each, then
optionally an LLM. Anything it cannot place is marked for review rather than guessed at.

---

## The order of attempts

`CategorisationEngine.categorise()` in `worker/categorisation/engine.py` tries these in order and
stops at the first that answers.

**Layer 0, rules.** ~~Condition-based overrides on one client.~~ **Condition-based overrides,
scoped to one client, to every client of a firm, or to a ~~trade~~ **sector, renamed 2026-11-17 by item 40**. Step 10bu, 2026-11-14.** Evaluated
before any lookup. **Highest priority first, then the narrower scope, client before firm before
sector, then the oldest rule.** Paul's decisions of 2026-11-14, amendments 565 and 568.

Condition types, from `_rule_matches()`: `contains` (substring, case-insensitive), `exact_match`,
`startswith`, `regex`. **The field tested is the supplier name or the vendor key and nothing else**,
Paul's decision 5 of 2026-11-14. ~~The field tested is `detail` or `vendor_code`.~~ **The stored
word for the supplier name was `detail` until commit `416b917` and is now `supplier_name`. Any
other field used to be read as the vendor key and now matches nothing.**

**Layer 1, client vendor lookup.** ~~Exact match on `(client_id, vendor_code)`.~~ **Exact match on
the supplier name first, then on `(client_id, vendor_key)` only where every name taught on that key
agrees on one code. Sub-step 10bs.9, 2026-11-13.** Where they disagree the receipt falls through to
the later layers and is held for review.

**Layer 2, firm vendor lookup.** ~~Exact match on `(business_type, vendor_code)`.~~ ~~**The same rule
on `(business_type, vendor_key)`.**~~ **The same rule on `(sector, vendor_key)`, renamed 2026-11-17 by item 40.** This pool is shared across every client of that sector.

**Layers 3 and 4, fuzzy match, client then firm.** String similarity through `fuzzy_match()`,
threshold 0.70, so a candidate must score 70% or better. Layer 3 tries the client's vendor keys
and layer 4 the firm's. **Both are held for review**, which is what makes an untaught name on a
disagreeing key safe.

**Layer 5, AI suggestion.** An LLM call, only when the engine was constructed with
`enable_ai_fallback=True`. Off by default: `__init__` takes `enable_ai_fallback: bool = False`.

**Unmatched, which is not a layer.** No layer answered. `match_source` is `unmatched`,
`confidence` is `none`, `needs_review` is 1, and no code is invented.

> **`engine.py` numbered its own layers three different ways until 2026-09-03 and now numbers them once, as above.**
> Its module docstring left rules out and called the AI layer 4;
> `categorise()`'s docstring called fuzzy-client 3, fuzzy-firm 4 and AI 5; the inline comments
> called them 3a, 3b and 4.
> **So a log line or a report saying "layer 4" named a different step depending on which set the reader had in front of them.**
> All three now read 0 to 5 with rules at 0. Paul's instruction, 2026-09-03. **`docs\specs\` still carries the old numbering** and is left
> alone: it is a specification with no importer, and amendment 82's rule is that history keeps its
> old values.

---

## Vendor code normalisation

`normalise_description()` then `extract_vendor_key()`, both in `engine.py`.

`normalise_description()`:

1. Lowercase and trim.
2. Remove a leading bank prefix, **only when a dash follows it**: dd, so, bgo, bgc, chq, tfr, bp,
   fp, ddr.
3. Replace `*` with a space. The code's own comment beside this line says it removes asterisks and
   everything before them, which it does not do; the whole string is kept.
4. Remove sequences of 6 or more digits, then 1 and 2 digit fragments.
5. Drop every word in `NOISE_WORDS` and every single-character word. `NOISE_WORDS` holds ltd,
   limited, plc, inc, co, uk, payment, to, from, direct, debit, credit, card, visa, mastercard,
   contactless, purchase, pos, online, mobile, london, manchester, birmingham, the, and, of, for,
   in, at, on, ref, reference, txn.

`extract_vendor_key()`, on the result:

6. Check the whole string against the aliases, then its first word.
7. Drop any purely numeric word, then any word in `LOCATION_WORDS`. If that empties it, fall back
   to the first word.
8. **If more than two words remain, keep only the first.** One or two words are kept as they are.

**Aliases are applied in `extract_vendor_key()`**, from `DEFAULT_ALIASES` in `engine.py`, which
maps `amzn`, `amz` and `amazon.co.uk` to `amazon`, `pp` to `paypal`, `transport for london` to
`tfl`, `sum up` to `sumup` and `goog` to `google`. The full normalised string is checked against
the aliases first, then its first word. **There is no alias file**: the map is in the code, and
`CategorisationEngine` copies it into `self.aliases` at construction.

### Worked examples

```
"APCOA - HAL - SS T5 MIDDLESEX GB"  ->  "apcoa"
"AMAZON* N22ES3KU4 Multi charger"   ->  "amazon"
"Nyx*Bp Tyre pressure"              ->  "nyx"
```

---

## Database schema

**`worker\\database\\schema.py` is the schema. The column lists that stood here are deleted
rather than corrected, and this section carries only what the schema cannot say for itself.**
Paul's decision of 2026-11-14.

~~The three tables as `worker/database/schema.py` defines them.~~ **Three column lists stood here,
one per table, and all three had drifted.** The two for the vendor tables named `vendor_key` as the
primary key when it is `mapping_id`, named a column `vendor_code` that does not exist and has not
for months, and gave the index and the unique key on that name. The third, for the rules table, was
wrong in five places beyond its own name. **A query written from any of them would have failed, or
worse, succeeded against a column holding something else**, which is the fault `CLAUDE.md` records
at length under its own schema section.

**`CLAUDE.md` met this and deleted its own column lists on 2026-09-11**, after a stale duplicate was
wrong for the third time. Its reasoning holds here: a second copy of a schema drifts, and the
obvious fix is to remove the copy rather than add something that keeps it honest. **This document
now keeps the reasoning and not the columns.**

### categorisations_client_vendors

This client's taught mappings, layer 1. One row per variant of a supplier's name, unique on the
client, the vendor key and the name together, which is what makes teaching the same supplier twice
an update rather than a second row.

### categorisations_firm_vendors

Keyed on business type rather than client, so one learned mapping serves every client of that type.
**Not the same columns as the client table**: there is no `detail`, and there is a `firm_id`.

**`firm_id` is deliberately not in the unique key.** Including it would split the learned pool by
firm and change behaviour. The column exists so the provenance of a learned mapping is captured
while it is still capturable.

**The pool is not segmented by sector in practice.** Every row carries sector `UNSPECIFIED`,
because no client has a sector and no control sets one. That is outstanding item 29 and it also
blocks sector rules.

### categorisation_rules, and its column list is gone deliberately

**The table is `categorisation_rules`.** ~~`categorisations_client_rules`~~ **Renamed and replaced
by step 10bu on 2026-11-14, commit `07f4e5b`**, because the old name described one scope of three
and its `client_id NOT NULL` was wrong for the other two. A rule now carries `scope`, one of
`client`, `firm` or `sector`, and one `scope_id`, plus `updated_at`. The old table is still in the
live database, empty, which is Claude Code's flag F5.

**The column list that stood here is deleted rather than corrected, and that is the point.** It had
gone stale in five places beyond the name: it listed `client_id`, which the table no longer has;
`vendor_code`, which has not been the column name for months; `condition_field` as `detail or
vendor_code`, where `detail` became `supplier_name` on 2026-11-14; `priority INTEGER NOT NULL
DEFAULT 50`, where the table now has no default; and it was missing `scope`, `scope_id` and
`updated_at`.

**`CLAUDE.md` met this exact problem and took the same decision on 2026-09-11**, deleting its own
column lists after a stale duplicate of the schema was wrong for the third time. Its reasoning
holds here: a second copy of a schema drifts, and the obvious fix is to remove the copy rather than
to add something that keeps it honest.

**`worker\database\schema.py` is the schema.** Read the columns there.

### ~~`business_type` and `trade` are the same thing under two names~~ **One name: `sector`**

~~Sub-step 10d.30 renamed the `categorisations` table's column from `business_type` to `trade`, and
`trade` is also the field name on a client record in `Intellibills\clients.json`. **The rename stopped at the column.** `categorisations_firm_vendors.business_type` still carries the old name,
and so does every parameter through `engine.py` and `repository.py`. Reading either name, expect
the same three values.~~

**SUPERSEDED 2026-11-17 BY ITEM 40, commit `b7dd500` and amendment 611.** The concept is called
`sector` in one place and in every place: the key on a client record in `Intellibills\clients.json`,
the column `categorisations.sector`, the column `categorisations_firm_vendors.sector`, its UNIQUE
key and `idx_firm_vendor_key`, every parameter through `engine.py` and `repository.py`, the log
wording and the tests. **The one exception, and it is deliberate**: `config.py` reads the old key
`trade` from a client record where `sector` is absent, so a record nobody has opened since still
works. The loaded record then carries `sector` alone.

---

## The tables are empty

**As at 2026-09-03, `categorisations_client_vendors` and `categorisations_firm_vendors` both hold 0 rows.** The database was rebuilt from `schema.py` on that date under sub-step 10d.22 and the
legacy vendor mappings were not carried across.

So every receipt processed today reached **Unmatched**, with `confidence none` and `match_source
unmatched`, and that is the engine working rather than failing: there was nothing to match
against. Mappings return either by import, below, or by `learn_from_correction()` when a
categorisation is corrected.

---

## How to use it

Every command below is run with the repository's own interpreter,
`.\.venv\Scripts\python.exe`, not the system Python. The system Python does not have this
project's packages.

### Importing vendor mappings

CSV columns, in this order: `vendor_key,vendor_name,detail,nominal_code,account_name`. **A file
with the older `vendor_code` header is still read**, which `import_vendor_csv.py` says at the top
of itself and does at line 39.

```
vendor_key,vendor_name,detail,nominal_code,account_name
apcoa,APCOA - HAL - SS T5,APCOA - HAL,6200,Vehicle Expenses
```

```powershell
.\.venv\Scripts\python.exe import_vendor_csv.py your_file.csv Client_001
```

The second argument is a `client_id` from `Intellibills\clients.json`. **The five that exist on 2026-09-03 are `Client_001` to `Client_005`.** An id that is not in the registry is not a client.

Verify:

```powershell
.\.venv\Scripts\python.exe -c "from worker.database.repository import Repository; r = Repository(); print(len(r.list_client_vendors('Client_001'))); r.close()"
```

### Creating a rule

**A rule is written on the Rules tab in IntelliBooks Desktop**, and that is the only route meant for
a person. The screen writes a `rule_saved` note into `Intellibills\\Resolutions\\`, the next poll
applies it through `worker\\receipt_rules.py`, and the pipeline publishes the client's rules back
for the screen to list. The note shapes are in that module's docstring.

~~A worked `repo.create_client_rule(...)` example stood here.~~ **Deleted 2026-11-14 rather than
corrected.** `create_client_rule()` no longer exists; the function is `save_rule()` and it takes a
scope and a `scope_id` where the old one took a `client_id`. **A code example of a function
signature is a copy of that signature, and it drifts exactly as a copy of a schema does**, which is
why the column lists above are gone too. Read the signature in
`worker\\database\\repository.py`.

### Testing a categorisation

```python
from worker.database.repository import Repository
from worker.categorisation.engine import CategorisationEngine

repo = Repository()
engine = CategorisationEngine(repo=repo, enable_ai_fallback=False)

result = engine.categorise(
    receipt_id="test_001",
    extraction_id="ext_001",
    supplier_name="APCOA - HAL - SS T5 MIDDLESEX GB",
    client_id="Client_001",
    sector="PHV_DRIVER",
)

print(result.suggested_code, result.confidence, result.match_source, result.needs_review)
repo.close()
```

---

## Troubleshooting

**Nothing is being categorised.** Check the tables are not empty, which on 2026-09-03 they are:

```powershell
.\.venv\Scripts\python.exe -c "from worker.database.repository import Repository; r=Repository(); print(len(r.list_client_vendors('Client_001'))); r.close()"
```

**Check what code the supplier name reduces to**, which is usually where a miss comes from:

```python
from worker.categorisation.engine import normalise_description, extract_vendor_key
norm = normalise_description("APCOA - HAL - SS T5")
print(extract_vendor_key(norm))
```

**List a client's rules:**

```python
from worker.database.repository import Repository
repo = Repository()
for rule in repo.get_client_rules("Client_001"):
    print(rule["rule_name"], rule["condition_type"], rule["condition_value"])
repo.close()
```

**A fuzzy or firm-level match** means the client's own mapping was missing. The fix is to add the
exact mapping to `categorisations_client_vendors`, which makes the next one an exact match.

**Several vendor names mapping to one code is expected.** `apcoa`, `apcoa parking drop off` and
`apcoa hal ss t5` all reduce to `apcoa`, and one mapping serves them all. When more than one
variant exists, `get_client_vendor()` returns the one with the highest `times_seen`.

---

## Performance, measured 2026-08 on 100 vendor rows with 74 distinct codes

- Client lookup: under 1ms, an index seek on `(client_id, vendor_key)`
- Full categorisation through every layer: under 10ms
- Fuzzy matching alone: under 5ms

Fuzzy matching is linear in the number of distinct vendor keys for that client, so these figures
grow with the table. They were measured on a populated database and the tables are empty now.

---

## Known conflicts, unresolved

**There are two charts of accounts and this engine uses the smaller one.**
`worker/categorisation/coa.py` holds a hardcoded set: 21 codes for `PHV_DRIVER`, 15 for
`CONTRACTOR`, 7 for `UNSPECIFIED`, all four-digit, counted from the file. The practice's master
chart lives in `IntelliCharts\`, and **nothing connects the two**: a code this engine suggests may
not exist in the master, and every master account outside those 21, 15 and 7 is invisible to the
engine. This needs a decision and has no step.

**The master is `IntelliCharts\COA_MASTER_v2.xlsx`, `Master` sheet**, published by
`publish_master.py` into `IntelliCharts\Chart Library\`. `COA_MASTER_v1.csv` was superseded on
2026-09-02 and sits in `IntelliCharts\Cockups\`. **No account count is stated here**, on the same
ground the design document gives: the chart is maintained, so any figure written into a document
goes stale.

**Every three-digit code in this document's earlier versions was legacy** and has been removed
rather than translated. Amendment 96 makes three-digit codes provably legacy. The earlier text
gave `104` as Parking & Toll Charges, `105` as both EV Charging and Special Parking - Stansted in
the same file, and `271`, `281`, `284` and `288` as live codes. **None of those codes exists in `coa.py` and no mapping from them to the four-digit chart is recorded anywhere**, so they could not
be corrected, only dropped. The examples above use codes that do exist: `6000` Repairs &
Maintenance, `6200` Vehicle Expenses.

~~**`get_coa_for_business_type()` is the only way to add a code to what the engine can suggest**, and
it reads the hardcoded dictionary. There is no import path from the master chart into it.~~

**CORRECTED 2026-11-17. No function of that name exists in production Python, searched that day.**
Layer 5 chooses from `worker\categorisation\receipt_accounts.csv`, the 66 accounts Intellibills
owns and ships, read by `load_receipt_accounts()` in `worker\categorisation\receipt_accounts.py`.
**Adding a code the classifier may suggest means adding a row to that file.** It was seeded from
`COA_MASTER_v2.xlsx` on 2026-09-05 and then frozen, so there is no live import path from the master
into it, which is the one part of the old sentence that still holds. The client's own chart is what
the answer is checked against afterwards, not what the model picks from.
