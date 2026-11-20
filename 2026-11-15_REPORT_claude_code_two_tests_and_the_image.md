# Report: two tests, and where a 320-pixel receipt came from

Written 2026-11-15, 09:25 to 09:36 GMT, both read from the clock (Europe/London;
the Windows shell prints `GMTST`, which is GMT Standard Time). By Claude Code,
for the consultant session. Brief:
`PROMPT_claude_code_2026-11-15_two_tests_and_the_320px_image.md`.

**This report is uncommitted.**

| Part | Outcome | Commit |
|---|---|---|
| 1, two tests | **Not built. The brief rested on my own wrong flag.** Paul decided: no tests, correct the record | **none** |
| 2, the 320-pixel image | Investigation only. **Changed nothing, made no model calls, no commit** | **none** |

**So this task produced no commit at all.** `HEAD` is still `58c959a`, and
`git status` shows nothing of mine except this report.

---

## Part 1. The two tests, retracted rather than written

### What I got wrong

Flag F1 of `2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md`
said no test covers the notes at either `ValidationResult` site in
`resolve_receipt()`. My evidence was that two hand mutations left the suite
green. **The suite was green because neither mutation changed anything that
can be observed.** They were equivalent mutants. I reported them as gaps
without checking whether the behaviour they changed could be seen at all.
**F1 is retracted.**

### The evidence, read before writing anything

**Site 1 (the folder gate, now at `service.py:1252`).** It runs only when
`validation.status == "ok"`. `validate()` in `worker\validation\rules.py` sets
`status = "ok"` only under `if not notes:` (lines 147 and 148), and it has one
`return`. **So when this branch runs, `validation.notes` is always `[]`.**
"The existing notes survive" keeps an empty list. Dropping it changes nothing.

**Site 2 (the `ok` override, now at `service.py:1291`).** I walked every read and
write of `validation` inside `resolve_receipt()` from the syntax tree and
printed it whole. After the override, `validation.notes` is read only at lines
1313, 1328, 1332 and 1333, all inside `if validation.status != "ok":`, which
cannot run once the status is `ok`. **The notes the `ok` path writes come from
`despite`** (lines 1363 to 1367 for the event, 1756 and 1757 for the
extraction row). **So `notes=[]` there is never read.** Keeping or dropping the
notes changes nothing.

**What can be observed is already tested** in `DecidedByOperatorTest` in
`tests\test_resolution_service.py`:

- the folder-gate reason: `test_a_client_with_no_folder_name_is_refused_even_with_the_keyword`
- the row carrying the failed checks: `test_the_failed_checks_go_on_the_extraction_row`
- one WARNING naming the receipt and every failure: `test_the_log_names_the_receipt_the_decider_and_every_failure`
- no WARNING on a clean settle: `test_a_valid_correction_with_the_keyword_warns_about_nothing`

### Decision

I put three options to Paul: no tests and correct the record; pin only what
can be observed, which mostly duplicates the four tests above; or stub
`validate()` to return `ok` with notes. The stub would model behaviour the real
function never has, which `CLAUDE.md`'s stub rule warns against. **Paul chose no
tests and correct the record.** Nothing was written for part 1.

### What this makes wrong in my own commit `39033c4`, offered and not done

Two comments I wrote in `worker\resolution\service.py` describe a behaviour
that does not happen:

- At the folder gate: "The notes are kept here." They are always empty.
- At the override: "`notes=[]` drops the failed checks on purpose ... an `ok`
  result does not carry the notes it overrides." Nothing reads the value, so
  nothing is dropped. The checks reach the row and the log through `despite`.

**The fix is to correct both comments in place, keeping the old wording struck
through.** At the gate, say that `validate()` returns `ok` only with no notes,
so the list kept is empty today and the line is defensive. At the override,
say that the value is never read after this point and the checks travel in
`despite`. Comment-only, one commit, and the suite cannot move. **Offered.**
The code itself stays as it is, because removing
`list(validation.notes or []) +` would lose notes the day `validate()` learns to
pass with a warning.

---

## Part 2. Where the 320-pixel image came from

**The answer, and what it rests on.** The 2026-07-08 Shell receipt is a crop,
at native resolution, from a 1,270 × 1,280 photo of four receipts lying side
by side. A Claude session made the crop and saved it in the client's
onboarding folder. Desktop imported it unchanged, and Intellibills stored it
unchanged. **Nothing in this system shrank it.** The resolution was limited
when four receipts were photographed in one 1,280-pixel frame.

**Confidence, by claim:**

- **High that nothing in Intellibills, Desktop's import or `upload.js` reduced
  it**: every copy has the same SHA-256, and the code paths write bytes
  unchanged (section 2.3).
- **High that it is a native-resolution crop of that group photo**: a pixel
  match with a control (section 2.4).
- **High that a Claude session produced the file**: from its signed C2PA
  manifest.
- **Which Claude session, or what it was asked: unknown.**

### 2.1 Pixel dimensions of every receipt document

I enumerated every row in `receipts`, read-only. **96 rows**, up from 71 when
the morning's brief was worked, so the pipeline has run since. **84 distinct
documents** by `file_hash`, and **every file is on disk**. Images were measured
from the file with `fitz.Pixmap`, with EXIF rotation not applied. PDFs were
measured as page 1 at the extractor's own 2× render. **A PDF's "width" is
therefore a render size, not a scan resolution.** The largest embedded image is
recorded separately, and for the narrow till-receipt PDFs it is 630 to 923
pixels wide. The full table, one line per row, is printed in the session and
saved as `dims.json` in the scratchpad.

**Under 1,000 pixels wide: 56 of 96 rows, and 45 of 84 distinct documents.**

| Width | Rows | Distinct |
|---|---|---|
| under 400 | 34 | 26 |
| 400 to 699 | 18 | 15 |
| 700 to 999 | 4 | 4 |
| 1,000 to 1,499 | 35 | 34 |
| 1,500 and over | 5 | 5 |

**The 45 distinct documents under 1,000 pixels, all enumerated:**

| What | Count | Widths |
|---|---|---|
| **Crops cut from group photos by a Claude session** (Shell and PGG Harborne, 2026-07-06 to 2026-09-21) | **25** | 244 to 500 |
| PDFs, narrow till receipts or small pages, measured at render size | 9 | 302 to 599 |
| Synthetic `TESTFIXTURE_car_wash_*.png` | 4 | 560 |
| Photos with a 1,280-pixel long side (licence application, TaxiPlus DBS, Bearwood Tyres) | 3 | 687 to 960 |
| Screenshots (Wembley parking, one dated 2026-09-09) | 2 | 828, 886 |
| `image0.jpeg` by email | 2 | 640 |

### 2.2 Dimensions against `receipts.source`

| Source | Rows | Under 1,000 wide |
|---|---|---|
| `desktop` | 86 | 51 |
| `email` | 4 | 3 |
| `phone` | 4 | **0**: all four are exactly 1,600 × 2,133 |
| `other` | 2 | 2: the same two PDFs as two `desktop` rows, by hash |

**All 26 distinct documents under 400 pixels came in through `desktop`.** That
is all 25 crops except the 500-pixel one, plus three PDFs measured at render
size. **But `desktop` is the route, not the cause**: it copies the file it is
given (2.3), and the 25 crops were small before they reached it (2.4).

### 2.3 Does anything in the system reduce an image?

**Intellibills, from the syntax tree.** I walked all 66 tracked production
`.py` files (everything outside `tests\` and `archive\`). I looked for imports
of `fitz`, `PIL`, `cv2`, `imageio`, `pymupdf`, `wand`, `pyvips` and `skimage`,
and for calls named `resize`, `thumbnail`, `get_pixmap`, `Pixmap`, `tobytes`,
`save`, `convert`, `reduce`, `shrink`, `scale` and `Matrix`. **There is one hit,
and it does not reduce anything.** `_pdf_first_page_to_base64()` in
`worker\extraction\openai_vision.py` renders a PDF's first page at `Matrix(2, 2)`,
in memory, for the model. An image is sent to the model unchanged.

**The archive write of section 20.2, step 2**, also from the tree. Every
production byte write, copy or move was listed with its enclosing function.
`save_file()` writes the attachment's bytes, `dest.write_bytes(data)`, and
`save_inbox_file()` writes `dest.write_bytes(file_path.read_bytes())`, both in
`worker\storage\store.py`. `write_client_copy()`, `file_statement()` and
`file_review()` use `shutil.copy2`. The inbox moves in `app.py` use
`shutil.move`. **None re-encodes.**

**The phone app's server function**,
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\PhoneApp\netlify\functions\upload.js`,
read whole. It writes `Buffer.from(imageB64, "base64")` at line 149, which is
the bytes the phone sent. **No reduction.**

**The phone app's page DOES reduce, in the browser.** In
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\PhoneApp\index.html`,
`downscale(file, 1600)` (lines 295 to 310) draws the photo onto a canvas
scaled to at most 1,600 pixels wide and re-encodes it with
`toDataURL("image/jpeg", 0.85)`. It is called for a receipt at line 284 and for
an image statement at line 403. **That is why all four phone rows are exactly
1,600 × 2,133.** It is not the 320-pixel cause, because 1,600 pixels across one
receipt is five times what the crop has. It is a reduction the brief asked me
to find.

**Desktop's import**, in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`.
The Receipt Inbox import (lines 3729 to 3760) writes `await f.arrayBuffer()`
unchanged and a sidecar with `source:"desktop"`. **No reduction.** There is a
canvas re-encode, `fileToDataURL(file, maxW)` at line 3944, at JPEG quality 0.8.
**Its only other two mentions are inside comments** (lines 3806 and 6578),
which say the old reduce-to-1,400-pixels route is gone. **This is a text
search, not a parse.** I did not parse the HTML's script, because I have no JS
parser and installing one is not mine to do.

**Where I looked and found nothing that reduces:** all 66 production Python
files, `upload.js`, and Desktop's import function. **Not looked at:** the email
client or phone that sent the two `image0.jpeg` files, and whatever made the
1,280-pixel group photos (2.5).

### 2.4 Is the 320-pixel file what arrived, or what was stored? What arrived

**Every copy has the same SHA-256, `6d2eae1f74bb...`, and is 117,542 bytes.**
That covers the original in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Clients\Shaun Brzyski\Onboarding\multiple receipts\Extracted indiv redeipts\`,
the five copies in `Intellibills\Receipt Inbox\Shaun Brzyski\Processed\`, and
the five archive copies under `Intellibills\Documents\Client_007\2026\11\`.
**All five sidecars say `source: desktop`** and name the onboarding file as
`original_filename`.

**The same holds for all 25 crops.** I hashed every file in the onboarding
`multiple receipts\` folder, 45 files, and **each of the 25 small fuel receipts
in the store is byte-identical to a file in `Extracted indiv redeipts\`**.

**Where the crop came from.** `multiple receipts\` holds seven group photos,
each "photo of 3 receipts" or "photo of 4 receipts", every one 1,280 pixels on
its long side. **I looked at
`2026-08-24 Fuel and car wash receipts - photo of 4 receipts, 8 Jul to Aug 2026.jpeg`
(1,270 × 1,280) myself.** The 2026-07-08 Shell receipt is the right-hand one of
four, with the 2026-07-17 receipt beside it. Its VAT table reads Nett £42.60,
VAT £8.51, and it is small in the frame.

**The crop is native resolution, tested rather than assumed.** I converted
both images to greyscale and slid a sampled grid of the crop's pixels over the
right of the group photo, in plain Python because numpy is not installed.

| Search | Best offset | Mean difference over every pixel |
|---|---|---|
| The crop as stored | (942, 115) | **1.84** grey levels, which is JPEG re-encoding noise |
| Control: the crop scaled to 0.9× | (972, 161) | **20.76** |

So the crop is the group photo's own pixels, cut out and saved again as a
JPEG. **There was no reduction at that step either.**

**Who made the crop.** It carries a C2PA content-credentials manifest in its
APP11 segment, which the group photo lacks. The manifest is signed by
"Anthropic Claude Content Signing", its claim generator is "Anthropic Files",
and it says "Claude provided this file at the request of a user and may have
created or modified" it. **Thirty-five of the 45 files in `multiple receipts\`
carry that signature**: all 25 in `Extracted indiv redeipts\` and 10 of the 13
in `Fuel before trading\`. None of the seven group photos carries it.

### 2.5 What this does and does not establish

**Established:** the 320-pixel limit was set when four receipts were
photographed in one 1,280-pixel frame, and nothing downstream reduced it.

**Inference, untested:** that the 1,280-pixel group photos are themselves
reduced from the phone's camera. They carry no camera EXIF, only a JFIF
header. Every one has a long side of exactly 1,280, and so do the three other
small `desktop` photos. **That pattern looks like a messaging app's resize,
but I have not established it and cite no source for it.**

**Still inference, as the brief requires:** that small size is what makes the
model misread the VAT table. Nothing here tests that. **The cheap test**,
which costs money and so is Paul's to authorise, is to re-run the 2026-07-08
receipt from a sharper source and compare. That needs a sharper source to
exist first (flag F2).

---

## Flags, each with a fix

**F1. The two comments in `39033c4` are wrong.** See part 1. **Fix: correct
both in place, comment only.** Offered.

**F2. The 25 crops are the whole of the small-image problem that the system
did not create, and the fix is at capture, not in the pipeline.** One receipt
per photo, through the phone app, gives 1,600 pixels across one receipt
against about 300 across four. For the 25 already stored, the only better
source is the paper or a full-resolution original, if the client still has
either. **Whether to ask for them is Paul's decision as the accountant.** The
brief rules out a resize and a minimum-size refusal, and I have built neither.

**F3. `fileToDataURL()` in `IntelliBooks-Desktop-v3.html` appears to have no
caller.** It is a canvas re-encode at JPEG quality 0.8, and the comments around
it say its route is gone. **Fix: delete it**, which is the consultant session's
file to change. **The claim rests on a text search, not a parse**, so confirm
before deleting.

**F4. The phone app re-encodes every receipt at 1,600 pixels wide and quality
0.85.** That is right for a single receipt and a deliberate size limit. It is
recorded because the brief asked for every reduction. **No fix recommended.**

---

## My own mistakes

1. **Flag F1 in the previous report was wrong** (part 1). I treated a mutation
   the suite did not catch as a gap in the suite. I never asked whether the
   mutation changed anything observable. **The brief for this task was then
   written from my flag**, which is the propagation `CLAUDE.md` warns about.
   Caught here by reading `validate()` and walking `resolve_receipt()` before
   writing a test.
2. **One Bash command began with `cd`**, against `CLAUDE.md`'s rule. It was a
   read-only search of the phone app folder. No harm, and the shell reset
   itself. Every later command used plain paths.
3. **My previous report said the morning's receipt count was 71 rows.** That
   was right then. It is 96 now because the pipeline has run since, so it was
   not a mistake, but anyone comparing the two reports should know why the
   numbers differ.

## State at the end

- No commit for either part. `HEAD` is `58c959a` on `feat/console-phase0`.
  Nothing pushed.
- Nothing in the repository, the database, OneDrive or the phone app was
  changed. The only file written is this report. Read-only scratch scripts and
  their output are in the scratchpad.
- No OpenAI calls were made in this task.
