# Note, 2026-11-16: every place the three words appear, for item 40

By the consultant session, for whoever briefs item 40. **Nothing was changed.**
No file was edited, no database write was made.

Paul's decision of 2026-11-14 is that the word is **sector**. Today the client
record calls it `trade`, the categoriser and the firm pool call it
`business_type`, and a rule's scope value is already `sector`.

---

## 1. The database: two columns, and every value is `UNSPECIFIED`

Queried read-only in `receipts.db` on 2026-11-16.

| Table | Column | Rows | Values |
|---|---|---|---|
| `categorisations` | `trade` | 130 | `UNSPECIFIED` x 130 |
| `categorisations_firm_vendors` | `business_type` | 9 | `UNSPECIFIED` x 9 |

**There is no third column.** Every table was walked and its columns read.

**This is the whole reason the rename is cheap now.** Not one row holds a real
sector, so the rename moves no data and can change no categorisation. Once a
client has a sector set, the same rename carries live values and a migration.

## 2. `scope` is NOT a rename target

| Table | Column | Rows | Values |
|---|---|---|---|
| `categorisation_rules` | `scope` | 1 | `client` |
| `rule_mapping_events` | `scope` | 2 | `client` |

`scope` holds `client`, `firm` or `sector`. **`sector` there is a value, and it
is already the right word.** Leave both columns alone.

## 3. The file contract, and this is the one piece with a migration

**`Intellibills\clients.json` carries `trade` on every client row.** Its keys,
read on 2026-11-16: `balance_sheet`, `capture_token`, `chart_code`,
`client_folder_name`, `client_id`, `client_name`, `created`, `emails`,
`entity_type`, `firm_id`, `mtd`, `mtd_basis`, `phv`, **`trade`**, `vat`,
`year_end`.

IntelliBooks Desktop maps it at `IntelliBooks-Desktop-v3.html:1369`:
`trade:"trade"`.

**So this key is read by both products from a file that already exists on
disk.** Renaming it is not a code change alone: the file has to be rewritten, or
both readers have to accept either key for a period. **That decision is not
made and belongs to Paul.**

## 4. The screen already disagrees with the stored value

The rule scope value is `sector`, and every label Paul sees says trade. In
`IntelliBooks-Desktop-v3.html`:

- `:9692` — `if(s==="sector")return "Trade: "+(id||"unset");`
- `:9721` — "A trade rule answers for every client whose trade is ..."
- `:9722` — "This client has no trade set, so a trade rule cannot be written yet"
- `:9813` — "This client has no trade set, so a trade rule has nothing to attach to."
- `:9814` to `:9815` — "A trade rule on UNSPECIFIED would answer for every client
  of every firm."
- `:10000` — the scope dropdown's third option reads "Every client in a trade"

**So the screen says one word and the record says another today.** Paul's
decision settles it as sector, which means these labels change too, and they are
operator-facing wording rather than code.

## 5. Occurrence counts

**These are counts of the WORD, matched on word boundaries. They are not counts
of this concept.** `worker\logging_setup.py` has one `trade` that is almost
certainly unrelated. **Every occurrence has to be read before it is changed, and
whoever does the work should produce their own count.**

### Production Python, 15 files

`trade` 53, `business_type` 85, `sector` 20.

| File | Counts |
|---|---|
| `worker\categorisation\engine.py` | business_type 27, trade 2 |
| `worker\database\repository.py` | business_type 22, sector 11, trade 10 |
| `worker\resolution\service.py` | business_type 21, trade 7 |
| `config.py` | trade 8, sector 4, business_type 2 |
| `worker\supplier_mappings.py` | trade 6 |
| `retroactive_categorise.py` | business_type 4, trade 2 |
| `app.py` | trade 4, business_type 2 |
| `probe_layer5.py` | trade 5, business_type 1 |
| `worker\database\schema.py` | business_type 3, trade 2, sector 1 |
| `worker\extraction_pipeline.py` | trade 3, business_type 2 |
| `worker\receipt_rules.py` | trade 2, sector 1 |
| `worker\vat_rates.py` | sector 2 |
| `probe_extract.py` | trade 1, business_type 1 |
| `worker\logging_setup.py` | trade 1 |
| `schema_info.py` | sector 1 |

### Tests, 45 files

`trade` 67, `business_type` 50, `sector` 16. The heaviest are
`tests\test_receipt_rules.py` (sector 13, trade 7, business_type 6),
`tests\test_firm_vendor_writer.py` (business_type 11, trade 3) and
`tests\test_layer_two_row.py` (business_type 10, trade 5).

### IntelliBooks Desktop

`trade` 15, `sector` 5, `Trade` 3. No `business_type` and no `businessType`.

## 5a. chart_type, missed by this note's first version

**Added 2026-11-16 after Paul caught the omission.** Sections 1 to 5 enumerated
`trade`, `business_type` and `sector` and never looked at `chart_type`. That is
the same defect this project keeps hitting: a set claimed without being fully
enumerated.

**Paul's decision of 2026-11-16: one value, and it is Sector.** The pair the
Charts sheet was using, Industry and Sector, becomes Sector alone. **His words:
"I think we were thinking of two different values, but let's keep it as one
value for now. Keep it simple. We can always change it later."**

**`General` is not in that pair and is read here as unchanged.** It separates the
six generic charts from the two industry-specific ones, which is a real
distinction rather than a second word for one idea. **If Paul meant General to go
too, this line is wrong and is the one to correct.**

| Where `Industry` appears | What |
|---|---|
| `COA_MASTER_v2.xlsx`, Charts sheet, row 6 | Against Financial Adviser and Private Hire Driver. The other six read `General` |
| `Chart Library\chart_library.csv` | Two rows |
| The eight published chart CSVs | Each carries its own chart_type |
| `publish_master.py:815` | Validates against `("Industry", "Sector", "General")` |

**The script already accepts `Sector`.** So the change is two cells on the Charts
sheet plus removing `Industry` from that validation tuple, and every published
file regenerates from the workbook.

**Nothing decides anything on chart_type.** No reference in the pipeline at all,
one in IntelliBooks Desktop. Changing the word breaks nothing.

## 6. What this note does not settle

- **Whether `clients.json` is rewritten, or both keys are accepted for a
  period.** Section 3. Paul's.
- **Whether the rename happens in one commit or several.** It spans the
  database, the pipeline, the tests and Desktop, and the two products must not
  be on different words at the same time.
- **Which occurrences are this concept and which are the ordinary English word.**
  Section 5.
