# VAT and the reading of receipts: what was learned before it was parked

Written 2026-11-15 by the consultant session, on Paul's instruction, when VAT
was parked. **Paul's words: "We need to park VAT. We are a long way from
perfecting this. And it is more than likely that I would not use this system
for a vat registered client."**

**This note exists so a session revisiting VAT does not start from nothing and
does not repeat the measurements.** Everything below was measured or read.
Where something is inference it says so.

---

## 1. The finding, and it is larger than VAT

**At low detail per receipt, no extracted field is stable. The gross included.**

Established 2026-11-15 by the consultant session, by grouping every receipt of
`Client_007`'s by `file_hash` in a read-only query of the live database. **Seven
hashes carry more than one receipt. Five of those read differently on
byte-identical files.**

| File hash | First reading | Second reading |
| --- | --- | --- |
| `abd94e32109d` | 2026-07-06 Shell, gross 25.00, no net or VAT | gross **26.10**, net 21.75, VAT 4.35 |
| `6d2eae1f74bb` | 2026-07-08 Shell, gross 50.01 three times; once 51.11 with 42.63 / 8.48 | gross 51.11, net **42.92**, VAT **8.19** |
| `c1bdf026e987` | 2026-07-14 Shell, net 47.85, VAT 9.56 | net **47.65**, VAT **9.76** |
| `5ffe3012960d` | Park Garage, invoice date **2026-07-13** | invoice date **2026-07-01** |
| `f32ba5c61ff1` | supplier `Shell U.K. Oil Products Limited on behalf of Shell UK Limited` | supplier `Shell U.K. Oil Products Limited` |

**The same bytes. Different answers.** VAT is where it was noticed, because the
VAT line is the smallest print on a till roll and a wrong VAT figure reaches a
return. The total and the date go wrong too, and those are what the books are
built on.

## 2. Why nothing catches it

**The validator tests internal consistency and nothing else.** On
`c1bdf026e987` both readings sum to 57.41, so both pass. On the 2026-07-08
Shell, 42.92 plus 8.19 is 51.11, so a reading that appears nowhere on the
document publishes `ok` at high confidence.

**A wrong figure that is consistent is worse than a wrong figure that is not**,
because consistency is what a person trusts.

## 3. The cause, established rather than inferred

By Claude Code, in `2026-11-15_REPORT_claude_code_two_tests_and_the_image.md`:

- **Nothing in this system shrinks an image.** All 66 production Python files,
  `upload.js` and Desktop's import were walked. The one reduction that exists is
  the phone app's page, which resizes to 1,600 pixels wide in the browser.
- **The 320-pixel image is a native-resolution crop**, cut by a Claude session
  out of a 1,270 x 1,280 photo of four receipts in the client's onboarding
  folder, matched at the photo's own resolution against a scaled control: mean
  difference 1.84 grey levels, against 20.76 for the control.
- **All eleven copies share one SHA-256**, and all 25 of the small fuel receipts
  are byte-identical to such crops.
- **45 of 84 distinct documents are under 1,000 pixels wide.**

**Inference, untested and labelled as such**: that the 1,280-pixel group photos
were reduced by a messaging app, and that size is what makes the model misread.

## 4. What the measure should be

**Pixels per receipt, not pixels per image.** 1,600 pixels holding one receipt
reads well. The same 1,600 holding four is 400 each and reads badly. **That one
idea covers both the small photo and the crowded one**, and nothing in the
system records either number today: `receipts` has seventeen columns and the
image's size is not among them.

`pymupdf` is already a dependency and already opens these files, so measuring
needs nothing new installed.

## 5. What was tried, and what it cost

| Tried | Outcome |
| --- | --- |
| **Telling the prompt where to read net and VAT** (item 36, built and withdrawn) | **Worse.** Old prompt 2 of 10 correct on the 2026-07-08 Shell; new prompt 1 of 10, with 6 of 10 settling on one wrong pair, 42.92 / 8.19. **A consistent wrong answer is the worse failure.** Not committed; the prompt was restored |
| **Reading several times and taking the majority** | **Endorses the wrong answer**, measured above: six runs out of ten agreed on a pair that is not on the document |
| **Upscaling, or cropping to the VAT block** | Adds no information. The print is the same size in pixels |
| **An implied-rate check** (Claude Code's option A, not built) | Free. On 24 reads it catches 12 of the 20 wrong and none of the 4 right. **Misses penny errors** such as 42.63 / 8.48 at 19.89%, which is inside any honest rounding allowance |
| **A second model call reading the VAT summary alone** (option B, not built) | Roughly doubles extraction spend on documents with a summary, and on this receipt would often disagree, which is correct but not an answer |

## 6. The mixed-rate set, enumerated

**Three receipts across five files, all `Client_004`**, read document by
document by Claude Code in
`2026-11-15_REPORT_claude_code_mixed_rates_and_two_comments.md`. Its rule: a
second rate means a second percentage printed on the document, and two codes
both printing 20% count as one rate.

- **RingGo, 4 September 2021**, 0% and 20%, held as a PDF and a screenshot.
- **RingGo, 30 October 2020**, 0% and 20%, also a PDF and a screenshot.
- **The O2 bill, 21 July 2021**, 20% and 0%.

Of the 42 documents that print a breakdown: 5 files and 3 receipts at more than
one rate, 35 files and 34 receipts at one rate, 2 printing no rate, and none too
faint to tell.

**Its earlier "about five" named the wrong set**: it included TaxiPlus, which
prints no rate at all, and missed the O2 bill.

**Two cases that are not mixed-rate and still matter to any check.**

- **TaxiPlus** prints three charges, one carrying no VAT, so it is mixed in
  substance while printing no percentage. A rate check would flag it every time.
  **That is Claude Code's inference; the check is not built.**
- **PGG Harborne, 2026-07-13**, prints one rate line whose percentage is cut off
  at the left edge. **Whether a percentage that cannot be read counts as printed
  is a rule somebody has to write.**

**So a VAT check needs a rule for documents printing NO rate as well as for
mixed-rate ones**, and that is a design decision rather than a threshold.

## 7. Paul's decisions, in his words, all still standing

- **On computing VAT where a document prints none**, 2026-11-15: "Yes but
  ideally the Vat amount should display as a different colour to indicate
  calculation. For a supplier who is not VAT registered the right answer is
  nothing." Amendment 581.
- **On how the system is to know a supplier is VAT registered**, 2026-11-15:
  "if a supplier is vat registered a vat reg no should appear on invoice." So
  the test is a registration number printed on the document and **no supplier
  registry is built**. Amendment 582. `_SYSTEM_PROMPT` does not ask for one
  today and the token appears nowhere in the production tree.
- **On the 25 small receipts**, 2026-11-15: "Do nothing with the 25. I am
  checking each one." **They are a test set and nothing else**: a known-hard
  case with right answers once he has checked them.
- **On going back to the client for better photos**, 2026-11-15: "No way. The
  whole point of this system is to make it easier for clients." **A fix that
  needs the client to do more is not a fix.**

## 8. The trap to carry forward

**An absence is not a fact.** A VAT registration number the model did not read
is not a supplier that is not registered, and on these images the model reads
the printed VAT table correctly in 1 to 3 runs out of 14. **If computing is ever
built, compute only where a number WAS read**: that understates the input tax
rather than inventing it, and shows as a blank rather than a figure.

## 9. What would have to be true before this is worth revisiting

1. **Detail per receipt high enough to read small print**, measured rather than
   assumed, and recorded on the receipt so the question can be asked at all.
2. **A ruling on mixed-rate documents and on documents printing no rate**, since
   any check needs both.
3. **A ruling on whether a computed VAT figure may reach a VAT return**, as
   against being shown on screen as an estimate. **The consultant session has
   not checked the rule and asserts none.**

**Until those are settled, the open items stay parked.** Item 36, where the
extractor reads net and VAT, and item 43, computing VAT where none is printed.
