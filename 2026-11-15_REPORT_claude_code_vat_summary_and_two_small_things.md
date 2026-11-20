# Report: the VAT summary prompt, and two small things

Written 2026-11-15, started 08:35 and finished 09:21 GMT, both read from the
clock (Europe/London; the Windows shell prints `GMTST`, which is GMT Standard
Time). By Claude Code, for the consultant session.
Brief: `PROMPT_claude_code_2026-11-14_vat_summary.md`.

**This report is uncommitted.**

| Part | Item | Outcome | Commit |
|---|---|---|---|
| 1 | 36, where the extractor reads net and VAT | **Built, measured live, did not help, withdrawn on Paul's decision.** Nothing committed | none |
| 2 | 41, the last two `type(x)(...)` | Built | `39033c4` |
| 3 | 42, the test file's name | Built | `58c959a` |

**What each claim rests on, kept apart as the brief asks.**

- **Part 1's verdict rests on 20 live `gpt-4o` calls on one receipt**, quoted in
  full in section 1.6, plus the four model reads already stored in the
  database. Ten runs per prompt is a small sample from a non-deterministic
  reader. **What it does establish is that the new wording produced no
  improvement on the receipt that caused the item.** It does not establish
  that the wording is harmful, or that it is useless on other receipts.
- **Parts 2 and 3 rest on the suite**: red before green for part 2, and
  mutations for both. The suite was run after the part 3 commit as well,
  because that commit adds a file path.

`2026-07-25_BUILD_STATUS.md` and `2026-11-14_LIST_outstanding_items.md` are not
touched.

---

## Part 1. Item 36

### 1.1 The prompt as it stands, quoted whole

This is `_SYSTEM_PROMPT` in `worker\extraction\openai_vision.py` at `e8f95b2`.
**It is also the prompt as it stands now**, because the change was withdrawn
(section 1.7).

~~~~text
You are a receipt data extractor. Extract the following fields and return JSON only, no other text:
{
    "supplier_name": "string or null",
    "invoice_date": "YYYY-MM-DD or null",
    "invoice_date_raw": "original matched string (e.g. 09/05/26) or null",
    "net_amount": number or null,
    "vat_amount": number or null,
    "gross_amount": number or null,
    "receipt_ref_number": "string or null (a visible transaction, ticket, or reference number on the receipt)",
    "receipt_time": "string or null (HH:MM time of day shown on the receipt, if any, 24-hour format)",
    "details": "string or null",
    "line_items": [{"description": "string, the item line as printed, without its amount", "amount": number or null}],
    "currency": "GBP"
}
For amounts use numbers only, no currency symbols. Use null for any field that cannot be determined.
For line_items, give one object per item line: "description" is the line as printed WITHOUT its amount, and "amount" is the line amount as a number. For "MILK SEMI SKIMMED 2L 1.45" that is {"description": "MILK SEMI SKIMMED 2L", "amount": 1.45}. Where a line shows no amount, use null for the amount rather than 0. Do not include subtotal, VAT, total, change or payment lines. Where the document has no itemised lines, use null for line_items. List at most 40 lines; if there are more, list the first 40.
~~~~

### 1.2 Does anything after the model already prefer a printed figure? No

I listed every place `net_amount` and `vat_amount` are assigned or read in
`worker\` and `app.py` using a grep for the field names, and printed the list
in full.

- **`worker\extraction\openai_vision.py`** passes the model's two figures to
  `establish_gross_from_vat()` and then into `ExtractionResult`. Nothing else in
  it touches them.
- **`worker\extraction\postprocess.py`** is read whole. It has three
  functions. **Only `establish_gross_from_vat()` touches net or VAT, and it
  acts only when `gross is None`**, which matches the brief.
  `resolve_invoice_date()` and `parse_ambiguous_date()` deal only with dates.
- **`worker\extraction\` has no second extractor.** `factory.py`,
  `retry_helper.py` and `stored_reply.py` do not read either field.
- **`worker\extraction_pipeline.py`** copies them into `save_extraction()` and
  into the sidecar on both branches, with no change.
- **`worker\validation\rules.py`** checks only that gross ≈ net + VAT within
  ±£0.02, and that each figure is a number.
- **`worker\resolution\service.py`** carries the operator's corrected figures,
  `merged[...]`. That is the person's figure, not the model's.
- **`app.py`** passes `None` for both on failure paths.

**So nothing between the model and the database compares the model's net and
VAT with anything on the document.**

### 1.3 How much of the estate prints a VAT summary

I read this from the documents themselves, because the database holds the
model's reading and not the paper. There are **65 distinct documents by
`file_hash`** across the 71 `receipts` rows, and every one is on disk. A
subagent opened all 65 and classified each. I re-counted its output file
programmatically (65 rows, 65 distinct hashes) and checked the 2026-07-08
Shell receipt with my own eyes.

| What the document prints | Documents |
|---|---|
| Net and VAT for the whole document, one line | 31 |
| A VAT summary with more than one VAT line | 11 |
| A VAT amount but no net | 2 |
| No VAT amount at all | 20 |
| Cannot tell (the photo cuts off above the totals) | 1 |

**42 of 65, about two thirds, print a net and VAT the model could have copied.**
The multi-line 11 are the five Shell Co-op Harborne till receipts, four RingGo
or Camden parking receipts with a 0% line and a 20% line, a TaxiPlus DBS
invoice at two rates, and one more. The subagent marked four rows as medium
confidence because figures are faint or cut off. Its full output is in the
scratchpad and is not part of the repository.

**This count is the size of the exposure, not the size of the fault.** The
stored reads of the other four Shell till receipts all match their printed
summaries (section 1.5). The fault seen so far is on one receipt.

### 1.4 The wording I wrote and tested

One paragraph, added straight after the "For amounts" line:

~~~~text
For net_amount and vat_amount: where the document prints a VAT summary (for example a table with columns such as VAT rate or code, Net or Nett, and VAT amount, or Net, VAT and Total lines on an invoice), copy net_amount and vat_amount from it exactly as printed. Where the VAT summary has more than one VAT line, for example two VAT codes or two rates, use the figures on its printed total line, never a single line's figures; where it has more than one VAT line and no printed total line, add the lines' figures together. Do not calculate net_amount or vat_amount from the gross and a VAT rate when the document prints them: a till rounds each line separately, so the printed figures can differ by a penny or two from your own calculation, and the printed figures win. Where the document prints no VAT summary, give net_amount and vat_amount as you otherwise would.
~~~~

**The two choices the brief left to me:**

- **More than one VAT line:** take the printed total line. Add the lines up
  only where no total line is printed.
- **Summary and arithmetic disagree:** the printed figure wins. Nothing new
  records the disagreement. My reasoning: arithmetic against the gross
  disagreeing by a penny is normal, because a till rounds line by line. 51.11
  divided by 1.2 gives 42.59 and 8.52, and the receipt prints 42.60 and 8.51.
  A printed summary that does not add up to the printed gross already goes to
  `needs_review` through the validator's ±£0.02 check.
- **The last sentence is deliberate.** The brief says to "derive them only where
  it has none". Telling the model to derive VAT on a document that prints none
  would be a new behaviour. That matters for a supplier who is not VAT
  registered, where the right VAT is nothing. So the wording leaves that case
  exactly as it was. **That is a decision for Paul, not one I took. See flag
  F3.**

**Proof that the instruction was present.** I wrote a source guard first,
`tests\test_vat_summary_prompt.py`. It read `_SYSTEM_PROMPT` from the syntax
tree, so a comment could not satisfy it. Red before the change: 3 failed, 1
passed. The passing test checked that the prompt is what goes out as the
system message, which was already true. Green after. I ran four mutations
against the whole suite. Three were caught as intended, by the guard's tests
alone. **One survived, and the fault was mine** (section 4). The guard has been
removed with the change, and a copy is kept in the scratchpad.

### 1.5 The live evidence

**The receipt.** It is the 2026-07-08 Shell Co-op Harborne receipt, £51.11.
The file I used was
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Documents\Client_007\2026\11\12495a90-2464-4516-8559-57b6ac1c3cea_2026-07-08 Shell Harborne - fuel and shop - £51.11.jpg`.
All four stored copies are 117,542 bytes. **I read the image myself.** The
summary is `VAT type 6, 20.00, Nett £41.68, VAT £8.33`, then
`3, 20.00, £0.92, £0.18`, then `Total £42.60, £8.51`. **The image is 320 by
1,015 pixels**, read from its JPEG header. The summary sits at the foot in
very small type.

**The method.** I used a scratch script, not in the repository, that never
imports `config`. It reads `_SYSTEM_PROMPT` from each file's syntax tree. The
old prompt is the `HEAD` copy and the new prompt is the working copy. It then
makes the same call `OpenAIVisionExtractor.extract()` makes: the same model
(`gpt-4o`, from `.env`), the same message shape, `max_tokens=1500`, and the
image sent as it is. It ran 10 calls with each prompt. It wrote nothing to the
repository or the database.

**The result.**

| Prompt | Runs returning 42.60 and 8.51 | The pairs returned |
|---|---|---|
| Old | **2 of 10** | 42.62/8.49, 42.92/8.19, **42.60/8.51**, 42.58/8.53, 42.92/8.19, 42.57/8.54, 42.63/8.48, **42.60/8.51**, 42.68/8.43, 42.59/8.52 |
| New | **1 of 10** | 42.92/8.19, 42.92/8.19, 42.63/8.48, 42.88/8.23, 42.98/8.13, 42.92/8.19, 42.92/8.19, **42.60/8.51**, 42.92/8.19, 42.92/8.19 |

The **stored** model reads of this image add four more, all made with the old
prompt: 42.92/8.19 (`4ba74017`, 2026-11-13), 42.61/8.50 (`d65dd7af`),
42.63/8.48 (`51538f62`) and 42.60/8.51 (`bf9dafb1`), the last three on
2026-11-14. **So the old prompt was right 3 times in 14, and the new one once
in 10.** Every one of the 24 reads gives a gross of 51.11, so the validator
passed them all.

**What I read into it, with how sure I am.**

- **High confidence that the new wording did not improve this receipt.** The
  count went the wrong way, but 2/10 against 1/10 cannot be told apart at this
  sample size.
- **Medium confidence that this is a legibility limit, not an instruction
  problem.** The model returns nine different pairs between the two prompts,
  which is what a reader guessing at digits it cannot resolve looks like. The
  old prompt's reads of the four other Shell till receipts, at 302 to 500
  pixels wide, all match their printed summaries. That is read from the
  database against the subagent's figures, one read per receipt, which is thin
  evidence. **This is an inference. I did not test it** with a sharper scan of
  the same receipt.
- **Speculation, and flagged as such.** The new wording seemed to pull the
  model towards one wrong pair: 6 of 10 runs gave 42.92/8.19, against 2 of 10
  with the old prompt. That is too small a sample to call it an effect.
  **Where 8.19 comes from, I do not know.** It is on no line of the receipt.

**The cost.** The new wording added 185 input tokens per call, 974 against 789.
Output averaged about 180 tokens. **At the gpt-4o list prices I remember,
$2.50 per million tokens in and $10 per million out, the 20 calls came to about
8 US cents. Those prices are unchecked in this session.** One earlier start was
stopped part way through (section 4, mistake 1). It may have made a few calls
that bought nothing.

### 1.6 Every raw_response from the live run

Quoted whole, as the brief asks. Each header line shows the parsed
net/vat/gross and the token counts.

~~~~text
model gpt-4o runs per prompt 10
===== OLD run 1: net/vat/gross = (42.62, 8.49, 51.11)  tokens in/out 789/177
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.62,
    "vat_amount": 8.49,
    "gross_amount": 51.11,
    "receipt_ref_number": "16871102106",
    "receipt_time": "06:23",
    "details": "Terminal ID: 05100201",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 2: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 789/177
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08/07/26",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded 6",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 3: net/vat/gross = (42.6, 8.51, 51.11)  tokens in/out 789/160
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08/07/26",
    "net_amount": 42.60,
    "vat_amount": 8.51,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {"description": "FS Unleaded", "amount": 50.01},
        {"description": "WRIG X C/BREZ10PK14G 3", "amount": 1.10}
    ],
    "currency": "GBP"
}
```
===== OLD run 4: net/vat/gross = (42.58, 8.53, 51.11)  tokens in/out 789/209
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.58,
    "vat_amount": 8.53,
    "gross_amount": 51.11,
    "receipt_ref_number": "1687110210024174",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell.",
    "line_items": [
        {
            "description": "*FS Unleaded (PUMP 5, £33.36 @ 1.499/ℓ)",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREE10PK14G 3 @ 1.10 (1.00 ℓ @ 1.10)",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
===== OLD run 5: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 789/170
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 6: net/vat/gross = (42.57, 8.54, 51.11)  tokens in/out 789/180
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.57,
    "vat_amount": 8.54,
    "gross_amount": 51.11,
    "receipt_ref_number": "1002 4174 168711020",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded 6",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 7: net/vat/gross = (42.63, 8.48, 51.11)  tokens in/out 789/182
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.63,
    "vat_amount": 8.48,
    "gross_amount": 51.11,
    "receipt_ref_number": "1002 4174 1687110120 6816",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
===== OLD run 8: net/vat/gross = (42.6, 8.51, 51.11)  tokens in/out 789/171
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.60,
    "vat_amount": 8.51,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREZI10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 9: net/vat/gross = (42.68, 8.43, 51.11)  tokens in/out 789/174
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08/07/26",
    "net_amount": 42.68,
    "vat_amount": 8.43,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREE10PK14G 3* 1.10",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== OLD run 10: net/vat/gross = (42.59, 8.52, 51.11)  tokens in/out 789/172
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08/07/26",
    "net_amount": 42.59,
    "vat_amount": 8.52,
    "gross_amount": 51.11,
    "receipt_ref_number": "1687110120",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREZE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 1: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/163
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "1687110120",
    "receipt_time": "06:23",
    "details": "Birmingham",
    "line_items": [
        {"description": "FS Unleaded", "amount": 50.01},
        {"description": "WRIG X C/BRZE10PK14G", "amount": 1.10}
    ],
    "currency": "GBP"
}
```
===== NEW run 2: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/174
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": "Thanks you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 3: net/vat/gross = (42.63, 8.48, 51.11)  tokens in/out 974/177
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.63,
    "vat_amount": 8.48,
    "gross_amount": 51.11,
    "receipt_ref_number": "1002 4174 1687110206",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 4: net/vat/gross = (42.88, 8.23, 51.11)  tokens in/out 974/177
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.88,
    "vat_amount": 8.23,
    "gross_amount": 51.11,
    "receipt_ref_number": "168711021000005",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 5: net/vat/gross = (42.98, 8.13, 51.11)  tokens in/out 974/181
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-26",
    "net_amount": 42.98,
    "vat_amount": 8.13,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded (PUMP 5; 33.36 * 1.499)",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BREZE10PK14G 3",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
===== NEW run 6: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/171
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "01214714963",
    "receipt_time": "06:23",
    "details": null,
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRZE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 7: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/198
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "1002 4174 1687110206",
    "receipt_time": "06:23",
    "details": "FS Unleaded, WRIG X C/BRZE10PK14G",
    "line_items": [
        {"description": "FS Unleaded", "amount": 50.01},
        {"description": "PUMP 5", "amount": null},
        {"description": "WRIG X C/BRZE10PK14G", "amount": 1.10}
    ],
    "currency": "GBP"
}
```
===== NEW run 8: net/vat/gross = (42.6, 8.51, 51.11)  tokens in/out 974/176
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.60,
    "vat_amount": 8.51,
    "gross_amount": 51.11,
    "receipt_ref_number": "1002 4174 168711002",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
===== NEW run 9: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/188
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "000013",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded (PUMP 5; 33.36 @ 1.499)",
            "amount": 50.01
        },
        {
            "description": "WRIG XC /BRZE10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== NEW run 10: net/vat/gross = (42.92, 8.19, 51.11)  tokens in/out 974/181
```json
{
    "supplier_name": "Shell Co-op Harborne",
    "invoice_date": "2026-07-08",
    "invoice_date_raw": "08-07-2026",
    "net_amount": 42.92,
    "vat_amount": 8.19,
    "gross_amount": 51.11,
    "receipt_ref_number": "002 0174 1687110210",
    "receipt_time": "06:23",
    "details": "Thank you for choosing Shell",
    "line_items": [
        {
            "description": "FS Unleaded",
            "amount": 50.01
        },
        {
            "description": "WRIG X C/BRE 10PK14G",
            "amount": 1.10
        }
    ],
    "currency": "GBP"
}
```
===== SUMMARY
OLD 2/10 returned 42.60 and 8.51; [(42.62, 8.49, 51.11), (42.92, 8.19, 51.11), (42.6, 8.51, 51.11), (42.58, 8.53, 51.11), (42.92, 8.19, 51.11), (42.57, 8.54, 51.11), (42.63, 8.48, 51.11), (42.6, 8.51, 51.11), (42.68, 8.43, 51.11), (42.59, 8.52, 51.11)]
NEW 1/10 returned 42.60 and 8.51; [(42.92, 8.19, 51.11), (42.92, 8.19, 51.11), (42.63, 8.48, 51.11), (42.88, 8.23, 51.11), (42.98, 8.13, 51.11), (42.92, 8.19, 51.11), (42.92, 8.19, 51.11), (42.6, 8.51, 51.11), (42.92, 8.19, 51.11), (42.92, 8.19, 51.11)]
~~~~

### 1.7 What was done with it

**I put it to Paul and he decided not to commit.** I did not read the clock
at that moment. It was between the session start at 08:35 and the next clock
reading at 09:19.
`worker\extraction\openai_vision.py` was put back with `git restore`, and
`tests\test_vat_summary_prompt.py` was deleted. Both are confirmed clean by
`git status`. **Item 36 is not fixed.** The prompt says nothing about where
net and VAT come from, exactly as before.

### 1.8 Flag rather than build: should anything check a stored net and VAT against the document?

**Yes, and my recommendation is a free check first, then a paid one only if
that is not enough.**

**Option A, a check on the implied rate. No extra cost. Recommended first.**
Flag `needs_review` where VAT divided by net is not within the existing
`config.VAT_RATE_ROUNDING_ALLOWANCE` (0.002) of a recognised rate.
`establish_gross_from_vat()` already uses that same table and allowance, so it
adds no new idea. **Measured against the 24 reads above, 4 right and 20 wrong, it
catches 12 of the 20 wrong ones and none of the right ones.** Those are every read with VAT of 8.43 or less, such as 19.08%
for 42.92/8.19. **It misses the penny errors**, such as 42.63/8.48 at 19.89%,
because a penny is inside any honest rounding allowance. **The catch, and it is
a real one:** a mixed-rate receipt is correct and still fails the check. The
RingGo receipts at 0% and 20%, and the TaxiPlus invoice at two rates, would go
to review every time. That is about five of the 42 summary documents, so the
check needs a way to stand down for a receipt the model says has more than one
rate. **That makes it a design decision, not a one-line fix.**

**Option B, a second read of the VAT summary alone. Catches penny errors,
costs money.** A second call asks only for the summary's total net and VAT.
Any disagreement with the first read goes to `needs_review`. Each receipt with
a summary would cost roughly one extra call, so extraction spend for those
receipts roughly doubles. **On this receipt it would not have helped much.**
The reader is wrong most of the time, so two reads would often disagree, which
is correct, sending it to review. Sometimes they would agree on a wrong pair,
as six new-prompt runs did.

**Option C, accept it and rely on the operator.** This is the current state.
Paul has corrected this receipt three times, which is how the item was found.

**What would make the item go away, if it is legibility:** a sharper image.
The phone app, or whatever produced a 320-pixel-wide photo of a till roll, is
worth checking before spending on A or B. **That is a question, and I have not
looked.**

---

## Part 2. Item 41, `39033c4`

**I walked the set myself** over `worker\` and the root scripts, using the
syntax tree and looking for a call whose function is a call to `type`. Printed
whole:

~~~~text
worker\resolution\service.py 1247 type(validation)
worker\resolution\service.py 1282 type(validation)
~~~~

Two, at the lines the brief gave. Part 1 moved nothing, because it touched a
different file and was withdrawn anyway.

**I read both sites before changing either.** `validate()` has one `return`,
and it returns a `ValidationResult`. Nothing reassigns `validation` between
`validate(candidate)` and either site. So naming the class changes nothing at
run time.

- **1247**, the folder gate, keeps its notes:
  `notes=list(validation.notes or []) + [...]`. Unchanged apart from the class
  name, plus a comment in the style `2693342` used.
- **1282**, the `ok` override, keeps `notes=[]`. **Does naming the class make
  the drop read as an accident? A little.** The bare `notes=[]` gave no reason
  either before or after the change. So I added a three-line comment saying
  the drop is deliberate, and why: the failed checks are logged at WARNING on
  the line above and carried forward in `despite`. **I checked that claim
  before writing it.** `despite` reaches the extraction row's notes at
  `service.py:1364-1367` and `:1756-1757`, by `grep`.

The import is added to the existing `from worker.validation.rules import (...)`
block. **One guard, extended:** `test_the_pipeline_names_the_class_it_builds`
in `tests\test_reference_veto_removed.py` now walks both files and reports
`file:line`.

**Red before the change:**

~~~~text
E       AssertionError: Lists differ: ['service.py:1247', 'service.py:1282'] != []
1 failed, 8 deselected in 0.38s
~~~~

**Green after.** That file had 9 passed. The whole suite had **1910 passed, 2
skipped, 1543 subtests**, which is 1914 less the four part 1 tests withdrawn.

**Mutations**, each run against the whole suite through `tests\mutation_harness.py`
with a unique anchor. Each changed one hunk and each was restored byte for
byte.

| Mutation | Result |
|---|---|
| Put `type(validation)` back at the `ok` override | **Caught**, by the extended guard alone |
| Folder gate drops its notes (`notes=[...]` without the existing ones) | **Not caught. 1910 passed** |
| `ok` override keeps its notes (`notes=list(despite)`) | **Not caught. 1910 passed** |

**The last two are not defects in this change.** The change was a rename and
did not alter either behaviour. **They show that neither the notes the gate
keeps nor the notes the override drops is pinned by any test.** See flag F1.

---

## Part 3. Item 42, `58c959a`

`git mv tests/test_hash_duplicate_ok_only.py tests/test_hash_duplicate_blocker.py`.
Git records the rename at **100% similarity**, so the file's content is
unchanged.

**Citations of the old name, found again with `git grep` across tracked files
and printed whole: four in code**, not the three the earlier report gave.

| File | Line | Kind |
|---|---|---|
| `tests\test_discard_client_copy.py` | 1413 | comment |
| `tests\test_step10f_duplicates.py` | 507 | comment |
| `tests\test_step10f_duplicates.py` | 614 | docstring |
| `worker\database\repository.py` | 1582 | comment |

**So it is three comments and one docstring.**
`2026-11-14_REPORT_claude_code_the_ok_wording.md` said "two docstrings and one
comment". `git log -S` shows **all four were added in one commit, `3628c35`,
before that report was written**, so the earlier count was wrong when it was
made. It was a Claude Code miscount, and the brief was right not to trust it.

I replaced each in place with a byte-level script. It checked each file's
count before writing, which was 1, 2 and 1, and kept the line endings as they
were (all four files are LF). **Afterwards, `git grep` in `*.py` finds no
remaining citation.**

**Not changed, deliberately:** the old name also appears in
`2026-07-25_CONSOLE_DESIGN.md` (amendments 579 and 580), in
`2026-11-14_LIST_outstanding_items.md`, and in four reports and two briefs.
They are dated records of what was true when written, and the design
document and list belong to the consultant session.

**Nothing else moved.** The renamed file run alone gives 16 passed and 48
subtests. The whole suite before the commit gave 1910 passed, 2 skipped and
1543 subtests. **After the commit, run again because the commit adds a path
that the `git ls-files` guards see, it gave the same: 1910 passed, 2 skipped,
1543 subtests.**

---

## Flags, each with a fix

**F1. Neither notes behaviour at the two `ValidationResult` sites in
`resolve_receipt()` is tested.** Both sites sit in `resolve_receipt()` in
`worker\resolution\service.py`, which I confirmed by walking the syntax tree.
Shown by the part 2 mutations. **Fix: two tests,
one per site.** Drive a correction for a client with no `client_folder_name`
and assert the extraction row keeps the earlier notes plus the folder note.
Drive a settle by decision and assert that the `ok` result carries no notes
while the row carries `despite`. Small, and each can be checked with one
mutation. **Offered.**

**F2. Item 36 stays open, and the obvious next step is to look at the image
source, not the prompt.** See 1.8. **Fix, if the cause is legibility: find what
produced a 320-pixel-wide photo of a till roll and stop it doing so.** I have
not looked, and I'm not offering to, because it is outside this repository.
**Option A in 1.8 is the cheapest guard in the meantime, but it needs a
decision on mixed-rate receipts first.**

**F3. Whether the extractor should ever derive VAT on a document that prints
none.** The brief's phrase "derive them only where it has none" implies yes.
For a supplier who is not VAT registered, the right VAT is nothing, and a
derived figure overstates input VAT. The current prompt does not say either
way. **This is Paul's decision as the accountant, so I'm not recommending
either way.** It only matters if the prompt is ever changed for item 36.

**F4. A small inaccuracy in the brief**, recorded because the brief asks for
it: the "two docstrings and one comment" count is wrong (see part 3). Nothing
else the brief says about the code turned out untrue. The two line numbers,
`establish_gross_from_vat()` filling only a missing gross, and the
`raw_response` figures 42.63/8.48 and 42.60/8.51 all match the code and the
database.

---

## My own mistakes, including the ones I caught

1. **I started the live run while the part 1 mutations were still running.**
   The script reads the new prompt from the working file, which the mutation
   harness rewrites during each mutation. So the run could have measured a
   mutated prompt. I noticed within the minute and stopped it. **Python had
   buffered its output, so it printed nothing, and I cannot tell whether it
   made no calls or a few.** At most a few cents was spent for no evidence.
   The real run waited for the mutations to finish, used `python -u`, and I
   confirmed with `git diff` that the file held only my change before
   starting.
2. **My part 1 guard had a substring hole.** It asserted `"printed total line"`,
   and that phrase also appears in "no printed total line" a few words later.
   So changing the instruction to "use the figures on its first VAT line" left
   the guard green: 1914 passed. It is the trap `CLAUDE.md` describes for
   mutation anchors, this time in an assertion. I fixed it by asserting the
   whole clause, and the same mutation was then caught. The guard was later
   withdrawn with the change.
3. **The first mutation output was empty while it ran** for the same buffering
   reason. That did no harm, but it is why mistake 1 was not caught sooner. I
   could not see which mutation was live.

---

## State at the end

- Commits on `feat/console-phase0`: `39033c4` (part 2) and `58c959a` (part 3),
  both committed by path. **The staged rename of
  `2026-11-14_HANDOVER_consultant_session.md` into `archive\` belongs to
  another session. It is still staged and is in neither commit.**
- Not pushed.
- `worker\extraction\openai_vision.py` is the same as `e8f95b2`.
- Five `.md` files modified by other sessions are untouched.
- This report is untracked and uncommitted.
