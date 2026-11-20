# Report: the mixed-rate set, and two comments

Written 2026-11-15, 09:57 to 10:03 GMT by the clock (Europe/London; the
Windows shell prints `GMTST`, which is GMT Standard Time). By Claude Code, for
the consultant session. Brief:
`PROMPT_claude_code_2026-11-15_the_mixed_rate_set_and_two_comments.md`.

**This report is uncommitted.**

| Part | Outcome | Commit |
|---|---|---|
| 1, which documents carry more than one VAT rate | Read and enumerated. **No commit, no change, no model calls** | **none** |
| 2, the two comments | Corrected, comment-only, syntax tree identical | **`83089f6`** |

---

## Part 1. Which documents carry more than one VAT rate

### A correction to the brief's premise first

The brief says "you opened and counted all 65 documents and nobody else has".
**I did not.** A subagent I started opened all 65, and my report said so in
section 1.3 ("A subagent opened all 65 and classified each"). I read only the
2026-07-08 Shell receipt and the group photo myself.

**So for this brief I read every one of the 42 myself**, in this session. I
did not take the subagent's notes as the answer. The 31 images I viewed
directly. Of the 11 PDFs, 6 have a text layer, which I printed with `fitz`.
The other 5 are scans with no text, so I extracted each one's embedded image
and viewed it. **No model was called and no database figure was used to
decide.** The database was read only for each document's `client_id`.

### How I decided, in one line

**A second rate is a second distinct percentage printed on the document**,
such as 0% and 20%. Two VAT codes or two lines that both print the same
percentage are one rate. Shell's codes 6 and 3 both print `20.00`, and
Hertz's two lines both print `0.20`.

### The result

| Answer | Files | Distinct receipts |
|---|---|---|
| **More than one rate printed** | **5** | **3** |
| One rate printed | 35 | 34 |
| **No rate printed**, so the question cannot be answered from the document | 2 | 2 |
| Too small or faint to tell | **0** | 0 |
| **Total** | **42** | **39** |

The 42 files are 39 receipts because three receipts were captured twice, once
as a PDF and once as a screenshot. Those pairs are marked below.

**Nothing went into the unreadable group.** Three documents have faint or
cut-off figures: the Windsor car park ticket, PGG Harborne 2026-07-13 and Shell
Harborne 2026-07-14. In each, the number of rate lines is still clear, so the
rate question can be answered even where a figure cannot.

### The multi-rate documents, in full

| Client | Supplier as printed | Date | Rates shown | File (hash) |
|---|---|---|---|---|
| Client_004 | RingGo, London Borough of Camden | 04 Sep 2021 | 0% (parking session), 20% (text messages) | `2021-09-04 £5.27 Westminster Parking .pdf` (`bf1e755ebf19`) |
| Client_004 | the same receipt, as a screenshot | 04 Sep 2021 | 0%, 20% | `Screenshot 2026-09-09 211905.png` (`1ca231ab8eb5`) |
| Client_004 | RingGo, London Borough of Camden | 30 Oct 2020 | 0% (parking session), 20% (text messages) | `2020-10-30 £3.80 Ringgo.pdf` (`c62b36f68353`) |
| Client_004 | the same receipt, as a screenshot | 30 Oct 2020 | 0%, 20% | `Screenshot 2026-09-10 095536.png` (`c9fcc5b7be1c`) |
| Client_004 | O2 | bill of 21 Jul 2021, by filename | "VAT @ 20.00% on £17.63" and "VAT @ 0.00% on -£1.00" | `MyO2Bill(21.07.21).pdf` (`6c80ad2eb4f7`) |

### The two with no rate printed

| Client | Supplier as printed | Date | What is printed | File (hash) |
|---|---|---|---|---|
| Client_007 | TaxiPlus | undated (filename says 2026-10-20, "date sent") | Three components: £5.00 + £1.00 VAT, £17.07 + £3.41 VAT, £49.50 government fee + £0.00 VAT. **No percentage anywhere, and no document-level net or VAT total** | `2026-10-20 TaxiPlus enhanced DBS check - £75.98 ...jpeg` (`3b6155447dde`) |
| Client_007 | GeniePoint, EQUANS EV Solutions Ltd | 29/09/2026 | Sub Total 29.17, VAT 5.83, Total £35. One VAT figure, **no percentage** | `2026-09-29 GeniePoint purchase confirmation - £35 pre-authorisation.jpeg` (`ca1fef6fe5b5`) |

**On TaxiPlus, and this is the one that matters for option A.** It prints no
rate, so by my rule it is in neither group. In substance it is mixed: one
component carries no VAT and two carry it. Its overall VAT on net is
£4.41 on £71.57, about 6.2%. **An implied-rate check would flag it every time.**
Working out its rates means calculating them from the figures, which is what
the brief says not to use. So the label stays "no rate printed", and this
paragraph is the warning.

### The one-rate documents, in full

| Client | Supplier as printed | Date | Rate shown | File (hash) |
|---|---|---|---|---|
| Client_001 | Tesco Petrol Filling Station, Ashford Middlesex | 06/05/22 | C 20% | `20220506_TESCO.pdf` (`025243118ce3`) |
| Client_001 | Tesco Petrol Filling Station, Slough Wellington | 09/05/22 | 20% | `20220509_www.tesoo.com_store-1ocator.pdf` (`e84199519413`) |
| Client_001 | ...NDS P YARDS CAR PARK, Windsor (left edge cut off) | 09/05/22 | 20%, one line; figures partly cut | `20220509_■NDS P YARDS CAR PARK.pdf` (`eab76a425fc4`) |
| Client_001 | Morrisons, Malvern | 11/05/2022 | G 20.0% | `20220511_My Morrisons.pdf` (`093f12686659`) |
| Client_001 | ASDA, Hayes | 15/05/22 | 20.0% | `20220515_ASDA.pdf` (`5559aaba5891`) |
| Client_001 | IMO Car Wash Merton, **test fixture** | none printed | 20% | `TESTFIXTURE_car_wash_no_date.png` (`bd10dd538ae5`) |
| Client_001 | IMO Car Wash Merton, **test fixture** | 04/09/2026 | 20% | `TESTFIXTURE_car_wash_valid_04sep.png` (`41d1d051b63e`) |
| Client_001 | IMO Car Wash Merton, **test fixture** | none printed | 20% | `TESTFIXTURE_car_wash_3_teach.png` (`cd4a7e303228`) |
| Client_001 | IMO Car Wash Merton, **test fixture** | 05/09/2026 | 20% | `TESTFIXTURE_car_wash_4_match.png` (`024be489f9a8`) |
| Client_004 | London Gatwick | 15/03/2026 | "VAT 20% INCLUDED" | `rcpt_mtu5x5ik_cexz1v.jpg` (`d72972a7add5`) |
| Client_004 | O2 | bill of 21 Jun 2021, by filename | "VAT @ 20.00% on £17.35" only | `MyO2Bill(21.06.21).pdf` (`0ad697fc45dc`) |
| Client_004 | Amazon, sold by Scc Cars | 18 May 2021 | 20% | `2021-05-17 £18.24 Adblue .pdf` (`68c17a751b88`) |
| Client_004 | the same invoice, as a screenshot | 18 May 2021 | 20% | `Screenshot 2026-09-10 093451.png` (`dab8e6025c2f`) |
| Client_004 | XTREME Bimmerc Cars LTD, invoice N/105 | 2022-11-29 | VAT (20 %) | `..._Receipt_2022-12-03T10_23_39.298-0000.jpg` (`3623851b2e93`) |
| Client_004 | XTREME Bimmerc Cars LTD, invoice O/16 | 2023-10-04 | VAT (20 %) | `..._Receipt_2023-10-04T15_33_42.994-0100.jpg` (`b22b66f9e244`) |
| Client_004 | XTREME Bimmerc Cars LTD, invoice M/86 | 2024-05-30 | VAT (20 %) | `Receipt_2024-06-03T11_28_07.298-0100.jpg` (`34bd7489f9b1`) |
| Client_004 | Hedin Automotive, Mercedes-Benz of Croydon | 16.09.2024 | Standard 20.00; both item lines marked S | `Receipt_2024-09-16T19_23_03.285+0100.jpg` (`bf7a5f1d1d4c`) |
| Client_006 | Sodium Software Ltd | from the text layer, not separately read | 20% | `INV-2026110237.pdf` (`987bada37a70`) |
| Client_007 | Hertz UK Rent-to-Buy, R2BUK202619711 | 16/09/2026 | 0.00, one line | `2026-09-16 Hertz invoice R2BUK202619711 ...jpeg` (`37b70daf6db7`) |
| Client_007 | Hertz (U.K.), TNCUK202636133 | 28/09/2026 | 0.20 on both lines | `2026-09-28 Hertz invoice TNCUK202636133 ...jpeg` (`11e9bd3c312a`) |
| Client_007 | Hertz (U.K.), TNCUK202637288 | 05/10/2026 | 0.20 on both lines | `2026-10-05 Hertz invoice TNCUK202637288 ...jpeg` (`604bc1596421`) |
| Client_007 | Hertz (U.K.), TNCUK202638072 | 12/10/2026 | 0.20 on both lines | `2026-10-12 Hertz invoice TNCUK202638072 ...jpeg` (`956e98de02ea`) |
| Client_007 | Hertz (U.K.), TNCUK202638960 | 19/10/2026 | 0.20 on both lines | `2026-10-19 Hertz invoice TNCUK202638960 ...jpeg` (`c7ded01f3856`) |
| Client_007 | Shell Recharge, invoice GB202600261132 | 14/10/2026 | VAT (20.00%) | `2026-10-14 Shell Recharge subscription invoice ...jpeg` (`1fa730051f0a`) |
| Client_007 | Shell Recharge, receipt GB202600261716 | 15/10/2026 | VAT (20.00%) | `2026-10-15 Shell Recharge receipt ...jpeg` (`38366839f49a`) |
| Client_007 | Shell Recharge, receipt GB202600263059 | 16/10/2026 | VAT (20.00%) | `2026-10-16 Shell Recharge receipt ...jpeg` (`06ef085d71a9`) |
| Client_007 | Shell Recharge, receipt GB202600264564 | 17/10/2026 | VAT (20.00%) | `2026-10-17 Shell Recharge receipt ...jpeg` (`a02afb4fc2ef`) |
| Client_007 | Shell Recharge, receipt GB202600266164 | 18/10/2026 | VAT (20.00%) | `2026-10-18 Shell Recharge receipt ...jpeg` (`243fed5b9cf1`) |
| Client_007 | Shell Recharge, receipt GB202600269248 | 20/10/2026 | VAT (20.00%) | `2026-10-20 Shell Recharge receipt ...jpeg` (`f32ba5c61ff1`) |
| Client_007 | Shell Co-op Harborne | 06-07-2026 | codes 6 and 3, both 20.00 | `2026-07-06 Shell Harborne ... £26.10.jpg` (`abd94e32109d`) |
| Client_007 | Shell Co-op Harborne | 08-07-2026 | codes 6 and 3, both 20.00 | `2026-07-08 Shell Harborne ... £51.11.jpg` (`6d2eae1f74bb`) |
| Client_007 | Shell Co-op Harborne | 11-07-2026 | codes 6 and 3, both 20.00 (stain over the total line; the VAT table is legible) | `2026-07-11 Shell Harborne ... £29.00.jpg` (`f60f59ad6f89`) |
| Client_007 | Park Garage Group, PGG Harborne (left edge cut off) | Mon 13 Jul 2026 | one rate line plus a totals line; **the rate value is cut off** | `2026-07-13 PGG Harborne - fuel - £40.45.jpg` (`5ffe3012960d`) |
| Client_007 | Shell Co-op Harborne | 14-07-2026 | codes 6 and 3, both 20.00 (VAT total faint) | `2026-07-14 Shell Harborne ... £57.41.jpg` (`c1bdf026e987`) |
| Client_007 | Shell Co-op Harborne | 17-07-2026 | codes 6 and 3, both 20.00 | `2026-07-17 Shell Harborne ... £41.58.jpg` (`56a9ed46c7cc`) |

**Two judgement calls in that table.** The car park ticket and PGG 2026-07-13
both have their left edge cut off. In each, one rate line is visible, so I put
them in "one rate". PGG's rate value itself is unreadable. **If the
consultant session's rule is that the percentage must be read, PGG moves to
"no rate printed", making it 34 files and 3 there.**

**Sodium's date** is the one I did not read. Its text layer gave the rate lines
and I printed nothing else.

### Against what I said before

Section 1.8 of my earlier report said the check "would wrongly flag the five
mixed-rate receipts" and named "the RingGo receipts at 0% and 20%, and the
TaxiPlus invoice". **Measured now:**

- **Three distinct mixed-rate receipts**, five files.
- **The set named was wrong as well as the number.** TaxiPlus prints no rate
  and the O2 bill of 21 Jul 2021 does. "About five" happened to equal the
  file count, but it was a guess written down as a number.
- **TaxiPlus would still be flagged** by an implied-rate check (see above).
  The set the check would wrongly flag is therefore probably the three
  mixed-rate receipts plus TaxiPlus. **That last sentence is inference about
  what the check would do. The check has not been built or run.**
- **The five mixed-rate files are all Client_004**, and four of them are two
  RingGo receipts each captured twice.

---

## Part 2. The two comments, `83089f6`

I found them by what they say. One by its text, "The notes are kept here."
(then line 1251). The other by the `ValidationResult(status="ok", notes=[])`
line it sits above (then line 1291). **My grep for "drops the failed checks on
purpose" matched nothing**, because the original comment wraps bold markers
round that phrase. I found it by reading the function instead.

**What each now says.** The old wording is struck, not deleted.

- **The folder gate:** there are no notes to keep. `validate()` sets `ok` only
  when its notes list is empty, so the list is always `[]` here. The
  `list(validation.notes or []) +` is defensive and nothing depends on it today.
- **The override:** nothing is dropped, because nothing reads the field again.
  `validation.notes` is read only inside `if validation.status != "ok":`, which
  that line has just made false. The failed checks reach the person through the
  WARNING and through `despite`, which the event and the extraction row are
  written from.

**Proof it is comment-only.** I compared `ast.dump()` of `HEAD`'s copy with the
edited file: identical, 212,352 characters each. Every one of the 17 changed
lines in the diff is a comment line, counted by script. **The negative
control:** changing one token in memory (`notes=[]` to `notes=None`) makes the
two dumps differ, so the comparison can fail. `py_compile` passes.

**Suite after the commit: 1910 passed, 2 skipped, 1543 subtests**, the same as
before. No file was added, so one run after the commit is the one that counts.

---

## Flags

**F1. The brief's premise that I had read all 65.** This is corrected above,
and the fix is already applied: I read the 42 myself this time. It is
recorded here because a brief that thinks a document was read by the session
that did not read it is the "a name in your context is not a record" fault
from `CLAUDE.md`, in a new place.

**F2. Option A needs a rule for receipts that print no rate**, not only for
mixed-rate receipts. TaxiPlus shows that "no rate printed" does not mean "one
rate". The obvious rule is that the check stands down whenever the document
prints components with and without VAT, or the model reports more than one
rate. **That is a design decision for Paul and is not offered as a small fix.**

## My own mistakes

1. **Section 1.8 of my previous report gave a set with "about" and no list**,
   and named one member wrongly and missed another. It was corrected here by
   reading.
2. **My first grep for the second comment matched nothing**, because I searched
   for a phrase my own earlier comment had split with bold markers. I found it
   by reading the function, not by trusting the empty result.

## State at the end

- One commit, `83089f6`, on `feat/console-phase0`. Not pushed.
- Part 1 produced no commit and changed nothing.
- No OpenAI calls. The database was read read-only for `client_id` only.
- This report is untracked and uncommitted.
