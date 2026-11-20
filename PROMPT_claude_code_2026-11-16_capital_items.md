# Capital items: the classifier asks three questions in order

Paul's decisions of 2026-11-16. Outstanding item 55 on
`2026-11-14_LIST_outstanding_items.md`. **This is the pipeline half. The wording
on the Receipts screen is the consultant session's and is not here.**

**First, push `3cb9aea` and `e984433`.** Count what is going and say the count.

---

## 1. What this is for

Nothing in the pipeline decides that a purchase is capital. Layer 5 chooses from
66 accounts and every one of them is an expense, so a receipt for a dashcam or a
set of tools is categorised as a running cost and nothing says otherwise.

**Paul's rule, in his order, and the order is the design:**

1. **Does it look capital?**
2. **If so, is it over the threshold?**
3. **Only if it is under the threshold does anything ask what expense account it
   should be.**

Above the threshold it is **referred to Paul and never posted by the system**.

## 2. The decisions, each as Paul gave it

- **The threshold is £50**, the firm default, first decided 2026-09-12 by
  amendment 349 and restated by him on 2026-11-16. A client may override it.
- **It applies on the cash basis and the accruals basis alike.** His reason:
  QuickBooks can switch a balance sheet or a profit and loss between the two and
  back, and it could not do that if an asset had been posted to expenses. How it
  is treated on the tax return is a separate question.
- **A capital item is written to assets on both bases.**
- **The account it is posted to is `0061 Office equipment - additions`.** It is
  on every library chart as of 2026-11-16.
- **Nothing is added to the 66** and no capital account is put in front of the
  classifier as a choice. Adding the five capital additions is what let a
  Halfords receipt become a capitalised car on 2026-09-05 and they stay out.
- **There is no fallback from `0061`.** A purchase under the threshold was never
  an asset, so nothing falls back: the classifier names the expense account that
  fits what was bought, from the 66, as it does today.

## 3. What has to be true at the end

1. The classifier can say that a purchase looks capital, **without any capital
   account being among the codes it may choose**.
2. Where it says so and the gross is **at or above** the threshold for that
   client, the receipt is a review item carrying its own wording, and it is
   **not posted**. The word Paul used is **capital item**.
3. Where it says so and the gross is **below** the threshold, the receipt is
   categorised as an ordinary expense, chosen from the 66.
4. The threshold is the client's where the client has one, and the firm's
   otherwise. **Nothing in the pipeline reads it today**; establish where it
   lives in the registry before you build against it.
5. The accounting method is **not** consulted. Both bases behave the same.
6. A receipt the classifier does not call capital behaves exactly as it does
   now. Nothing about the ordinary path changes.

## 4. Decide these yourself and say what you decided and why

- **Whether the second question is a second call or a second field.** Paul's
  order means the expense account is only needed in the under-threshold case,
  which is the rarer one. Say what each costs and which you chose.
- **What the referral looks like on the published item**, so the Desktop end has
  something to read. **Say what you published and in what field**: the
  consultant session builds the screen against it and the two must not be
  invented separately.
- **At or above, or strictly above.** Paul said over £50. Say which you built
  and why, so the boundary is on the record rather than in the code only.

## 5. Do not

- Do not add any account to `receipt_accounts.csv`.
- Do not write a fallback for `0061`.
- Do not touch `2026-09-05_DESIGN_receipt_accounts.md`; it is the consultant
  session's and is already corrected.
- Do not build anything on the Receipts screen.

## 6. Tests and mutations

Red before green on every behaviour above, including a capital purchase under
the threshold and one at exactly the threshold. Full suite green before you
start mutating. Anchors asserted to match once, each printing its own diff.

**This change costs an OpenAI call per receipt that reaches layer 5.** Say in the
report what the change does to that cost.

## 7. Report

`2026-11-16_REPORT_claude_code_capital_items.md`.

Carry the push count, the red output, what you decided under section 4, what you
published for the Desktop end, the cost note, anything this brief did not settle,
and your own mistakes.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs.
