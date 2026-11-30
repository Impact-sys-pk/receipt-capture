# Screen script: Shaun Brzyski's waiting Uber statements, end to end

Rewritten by the consultant session, Cowork, 2026-11-30 21:41 GMT, chat "7 Uber statement batch".
Replaces the version of 2026-11-30 16:52, which described a world that changed twice that evening.
Client_007, client folder `Shaun Brzyski`, Uber id `shaun_brzyski`.

Every control named here was read in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
md5 `8b284c02ed68944ae4aacf0abde1c407`, on 2026-11-30 between 21:08 and 21:41 GMT, with the line
number noted beside each. Folder paths come from
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json`, read the same
evening, and not from any constant in code.

This is a batch of several weeks, not one week. Every check below is a count.

## 0. What is already true

Checked on 2026-11-30, not assumed.

| Thing | State |
|---|---|
| Claude Code's pipeline work, D25, D26, D28, D29 | Landed, commit `8ddbbb3`, step 10bw marked BUILT |
| The backfill's `--write` | Run at 20:44. 14 `statements` rows written, 14 receipts set `reclassified`, database copied first |
| Shaun Brzyski's `bank_attachment` receipts | 0. Counted at 20:52 with `check_bank_attachments.py`. D27 no longer bites on this client |
| `INBOX.Possible Duplicate` | Created by Paul |
| The pipeline | Running |
| The Uber parser writing into the client folder | Stopped, D34. `clients_root` removed from `FIRM_REGISTRY["intellitax"]` in the parser's `worker\config.py` |
| The client folder now | 14 files in `Source Docs\2026-27\Platform statements\Uber\`, `Uber_2026-07-06.pdf` to `Uber_2026-10-05.pdf`, no `-2`. Listed at 20:59 |

**Not checked, and it is the one before-picture missing.** Which weeks the Uber parser already
holds, under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Platform Income\intellitax\shaun_brzyski\uber\`.
The consultant session has no read access to that folder. Section 10 is why it matters.

## 1. Run the Outlook rule

Yours. It sends the waiting emails from `bills@intellitax.co.uk` to the pipeline's mailbox.

**Write down how many emails you release.** Every count below is measured against that number.
Call it N.

## 2. The pipeline takes them in

Automatic. Nothing for you to do. Up to five minutes a poll.

Per email:

- The PDF is saved to `Intellibills\Documents\{client_id}\{year}\{month}\` and never moved again.
- Claude Haiku classifies it. The answer wanted is App Statement, platform Uber.
- `uber_week_ending()` reads the week ending off the PDF text. It refuses anything that is not a
  `.pdf`, with a reason written for the Documents tab.
- A `statements` row is written and the PDF is copied to
  `Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\Uber_{week ending}.pdf`.
- An item is published into `Intellibills\Incoming\Attachments\`.

**Check.** That folder gains one file per new week, each named `Uber_{week}.pdf`. A week you already
had is replaced, not added, which is D21a. **A file named `Uber_{week}-2.pdf` means the replace did
not fire. Stop and say so.**

**None of this has ever run on a live Uber statement.** The classifier has made one real run, at
18:44 on 2026-11-30, on four emails, and none was an Uber statement. If a week does not appear,
read `C:\Intellibills\logs\run.log` before doing anything else.

## 3. The Documents tab

Open IntelliBooks Desktop with Shaun Brzyski selected, and go to the Documents tab.

The drain runs by itself, twice: when the client is opened, line 3502, and when the Documents tab is
opened, line 12087. **Check Documents**, line 325, is a spare and you should not need it.

**Check.** The tab shows one row per week, kind App Statements, and
`Intellibills\Attachments\Client_007-attachments.json` exists. If the tab reads "No Attachments for
this client yet. Press Check Documents to take in anything the pipeline has published.", line 2226,
the drain found nothing.

That drain has run for real once ever, on Client_004 on 2026-11-30.

## 4. Feed the parser

Yours, and this is the join between the two systems. Nothing hands the PDFs over.

From `C:\LastingImpact\uber-phase1-ingestion-worker`, run `start-ui.bat` and open
http://127.0.0.1:8000. Upload the same PDFs.

**Take them from the client folder**,
`Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\`, so the filenames carry the
week. The parser's own `HANDOVER.md` section 2 records that an upload through the UI loses the
original name, which is a known gap and does not stop the run.

**Check.** Each week appears in the parser's run list as SUCCESS, and the Checks column is clean.

## 5. Consolidate

Yours. Press **Consolidate** in the parser's window.

**Check.** The weekly workbook and the summary CSVs under
`Platform Income\intellitax\shaun_brzyski\YE 2027\uber\` carry each new week, and the parser's
status line reports no week needing checking.

## 6. Import the weeks

In IntelliBooks Desktop, Shaun Brzyski selected.

1. The stat tile **Uber weeks waiting**, line 202, shows a count. Expect the number of weeks that
   are new to the books, which may be fewer than N. Section 10.
2. Press the green **Import Uber Weeks**, line 211. If it is missing, the message at line 4859 names
   which of three things is absent: a Platform clearing account named Uber, the Platform statements
   folder on Firm Settings, or this client's Uber id on Client Settings.
3. Set **Bank transfers go to** and **Cash collected goes to**, lines 4877 and 4878. Nothing posts
   until both are set.
4. Tick every week reading **Not posted**, line 4902. Only those rows have a tickbox.
5. Press **Post Selected Weeks**, line 918.

**What appears afterwards.** A toast reading `Posted N Uber weeks as M new transactions, ready to
check and Post Selected.`, line 5147. It names any week refused and any statement not attached.

**Check, and it cannot be passed by a half-done import.** Every week you ticked reads **Posted** and,
beside it, **Statement attached**. The attach happens inside the same press, line 5139, item 80.

## 7. If a statement did not attach

The row shows **Attach statement** as a link instead. Press it, or **Attach all missing** at the foot
of the window, line 916.

**Check.** The row reads Statement attached, and `Intellibills\Attached\failed\` gains nothing.

## 8. Post the transactions

The import creates the transactions. It does not sign them off.

1. Bank Transactions tab.
2. Each row has its own **Post**. The toolbar has **Post Selected**, line 227, for several at once.
   That toolbar is hidden until rows are ticked.
3. Post the weeks' transactions.

Post writes an `attached` note into `Intellibills\Resolutions\`. The pipeline applies it on its next
poll, up to five minutes.

**Check.** `Intellibills\Resolutions\failed\` gains nothing. If a note lands there, read it before
going on.

## 9. The client folder copy

The firm's `client_copy_trigger` is `post`, read in `firms.json`, so the copy is written when the
note is applied and not before.

**The final check, and it is the one that proves the path.** After the next poll,
`Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\` holds exactly one file per
week, each with the plain `Uber_{week}.pdf` name, and the total is 14 plus the number of weeks new
tonight.

Both the email arrival of section 2 and the attach of section 7 write to that path. D21a says a week
holds one file, the newest. A `-2` beside any of them means the replace did not fire, and that is a
defect worth reporting either way.

## 10. The two ways this ends as a no-op rather than a failure

Neither is a fault. Both mean the run proved less than it looked.

**One, the weeks are already in the books.** Outstanding item 75 closed on 2026-11-22 with
Client_007's 14 weeks already imported and given their statements. Those are the weeks ending
2026-07-06 to 2026-10-05. If the released emails are those same weeks, section 6 shows them as
**Posted** already, no tickbox appears, and nothing new is written. The path is only proved by a week
ending after 2026-10-05.

**What it looks like:** **Uber weeks waiting** reads 0, or the Import Uber Weeks window shows every
row green and Posted.

**Two, the parser blocks the week as a hash conflict.** The parser's consolidation rule is that the
same period arriving with a different hash is left out of the ledger and listed in the status JSON.
A week Shaun sent twice, saved twice, is two PDFs with the same content and different bytes. The
parser's own `HANDOVER.md` records exactly this on 2026-11-10: two of his files both covered 27 July
to 3 August, with identical extracted text and different creation dates.

IntelliBooks Desktop then shows that week as **Refused: posted before from a different copy of this
statement. The parser has re-read this week; decide which is right before anything changes. To take
the new copy, undo the old one and import again.**

**What it looks like:** a red row in the Import Uber Weeks window, or a week missing from the
parser's ledger with an entry in `uber_consolidation_status_YE2027.json`.

## 11. What this batch does not prove

- Step 10br end to end. No `change_kind` or `attachment_deleted` note has gone from the Documents tab
  through the pipeline. The step stays outstanding whatever this batch shows.
- The pointer of D25, unless you deliberately attach the same PDF to a second transaction.
- A change of kind into an App Statement, D28. This route does not go through it.
- The `removed` item on the Documents tab, which needs one delete and then a drain.
