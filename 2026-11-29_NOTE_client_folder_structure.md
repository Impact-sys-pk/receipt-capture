# Note: client folder structure and the client portal

Opened 2026-11-29 by the consultant session, chat "3 Uber statements filing design".
Holds decisions taken in that chat that are not yet built and not yet in
`2026-07-25_CONSOLE_DESIGN.md`. Each one moves into the amendment record when it
is scheduled.

## D1. How a document written by Intellibills gets a client portal folder

**Decision, Paul, 2026-11-29: a separate reconciling script, not a call from the
pipeline. Interim, for the current stage; revisit before it is built.**

### What the decision is about

Sodium shows a document to a client at a portal path held in `portalFolderPath`,
a field on Sodium's own document record. It is read from that record and from
nowhere else. The field is absent on most documents, and absent is the normal
state.

Every file Intellibills writes into `Clients\` is untracked: Sodium can see it in
OneDrive but holds no document record for it, so there is no record to carry a
portal path. Giving an Uber statement or a receipt its own place in the portal
therefore needs three things, not one:

1. the file written into OneDrive, which `worker\client_copy.py` already does;
2. a Sodium document record created for it, which is what tracking means;
3. `portalFolderPath` and `visibleInClientPortal` set on that record.

Steps 2 and 3 are Sodium API calls. The question was where they run.

### The two options

**A. The pipeline makes the calls when it writes the file.** Exact, one document
at a time, nothing to reconcile.

**B. A separate script reconciles afterwards, on a schedule or on demand.**
Intellibills stays ignorant of Sodium.

### Why B was chosen

- **The pipeline's own design.** `worker\client_copy.py` exists so that one gated
  function is the only writer into `Clients\`. Option A puts a network call to a
  third party inside that gated local write, on a path that runs every five
  minutes.
- **Intellibills is the system of record for receipts.** It should not fail, or
  stall, because the practice management tool is down or has changed an endpoint.
  Today the two share a folder and nothing else.
- **Nothing needs it to be immediate.** A client does not need a statement in the
  portal within five minutes of a Post.
- **A sweep is recoverable.** Run it again. A failed write-time call leaves a
  document tracked and not placed, or placed and not tracked, and is found later.

### What was accepted as the cost

The two systems drift between runs, and a reconciling script that silently stops
is a script nobody notices. It needs a log that is actually read, in the way
`Scripts\adder-log.txt` is read.

### What would change the decision

A Sodium webhook for documents, which would make this event driven instead of a
sweep. The webhooks Sodium added on 2026-11-16 cover new, changed and archived
clients and new and completed tasks only.

### Not tested, and to be tested before this is built

- Whether sharing a storage folder reliably creates a document record for every
  file in it. Seen once, on 2026-11-28: `proposal-ke001_1152.pdf (external)`
  became the tracked document `proposal ke001 1152` when Share all was switched
  on for `Onboarding` on PHV Test.
- What `portalFolderPath` is set to when that happens.
- Whether a document moved to another portal folder keeps that path when new
  documents arrive in the folder it came from.

### Where the bulk write would go

`PUT /tenants/{tenant}/clients/{client}/clientdocument/portal-folder`, named
Move Documents to Portal Folder in Sodium's API operations list. Read on
2026-11-29, not called.

## D2. The top-level folders of a client folder

**Decision, Paul, 2026-11-28 and 2026-11-29.**

```
Clients\{client folder name}\
    AML\
    Accountancy Bills\
    Accounts\
    Archive\
    Capture Reports\
    Correspondence\
    Handover Pack\
    Onboarding\
    Signed engagement letters\
    Signed proposals\
    Source Docs\
    Workings\
```

`Client Uploads` was in the list on 2026-11-29 and was dropped the same day: the
Sodium folders in D8 cover what it would have held.

`Onboarding` survives. `Scripts\onboarding-folder-adder.ahk` creates it in every
client folder and keeps doing so.

Levels below AML, Accountancy Bills, Accounts, Archive, Correspondence and
Onboarding are not decided.

`Engagement Letters` was in the list and was removed on 2026-11-29. Paul: it
has to be as per the Sodium filing settings, which state `Signed engagement
letters` and `Signed proposals`. Two of D8's nine Sodium folders therefore
carry this filing. Paul, 2026-11-29: temporary in D8 means under review, and
everything here is under review.

Shaun Brzyski's `letter-of-engagement-sh001.pdf` and `proposal-sh001.pdf` were
moved into them the same day. Both carry an Acceptance block reading "Client
Name: Shaun Brzyski, Date Signed: 15 October 2026". The two folders were
created by hand ahead of either Sodium route firing, which Paul confirmed is
correct. Whether Sodium files into a folder made by hand is not tested.

## D3. Source Docs, and where the tax year sits

**Decision, Paul, 2026-11-29: the year is level 3, counting the client name as
level 1, on every branch that has a date.**

**Amended, Paul, 2026-11-29: `Bank Statements\` and `Other Attachments\` have
no year level.** The pipeline holds no date for those two kinds at the moment
it files them. Read in `worker\attachments.py`: an App Statement gets
`week_ending`, worked out by `app_statement_period.uber_week_ending()` when it
is not supplied, and is filed through `statement_destination()` with
`determine_tax_year(week_ending)`; a Bank Statement or an Other Attachment goes
to `attachment_destination(folder, kind, filename)` with no date argument, and a
kind change sets `week_ending` to None for both. The only dates on their
`attachments` row are `email_received_at` and `created_at`, which are arrival
dates, so a year folder would file a March statement emailed in May under the
wrong year and flag nothing.

**Filing them under the arrival year was rejected on that ground.** Putting them
at the client root, outside `Source Docs\`, was also rejected: they are source
documents.

**This can be revisited.** The `attachments` table holds 0 rows, counted in
`C:\Intellibills\db\receipts.db` on 2026-11-29, so nothing is filed there yet
and a later change moves nothing. That table carries its own `filed_path`, and
D6's `client_folders` setting already holds a `{tax_year}` token whose position
is the firm's, so adding the year later is a setting edit plus a migration of
the same shape as the one D5 needs. What it needs first is something that reads
a bank statement's own period, the equivalent of `app_statement_period.py` for
Uber, which does not exist.

```
Source Docs\2026-27\Receipts\
Source Docs\2026-27\Platform statements\Uber\
Source Docs\Bank Statements\
Source Docs\Other Attachments\
```

**Why level 3 rather than the year last.** Both were drawn out in full. Year last
gives a rule that does not hold at a fixed depth: `Accounts\2026-27\` has the year
at level 3 while `Source Docs\Receipts\2026-27\` has it at level 4 and
`Source Docs\Platform statements\Uber\2026-27\` at level 5. Year at level 3 holds
for every branch that has a year.

**Archiving did not decide it.** Paul, 2026-11-29: archiving can be automated and
is not a major issue. It had been the original reason for the year sitting higher.

**What is given up, and it was accepted.** With the year at level 3, two
consecutive years are in different branches, so crossing a year boundary in File
Explorer is up two and down two rather than one click.

## D4. The year label

**Decision, Paul, 2026-11-29: `2026-27`.** It is what the client folders already
use and what `determine_tax_year()` in `worker\filing.py` already produces, so no
code changes for the label itself. ~~Engager used `YE 2021`; that form is not
used.~~

**Amended, Paul, 2026-11-29: the label is a firm setting, and `YE 2027` is one of
its three values. See D17.** `2026-27` stays the default and stays the canonical
form everywhere else.

## D5. The client IntelliBooks folder is removed

**Decision, Paul, 2026-11-29.** `Clients\{client}\IntelliBooks\` goes, and its
children move up into the structure in D2.

**What the parent was for.** Amendment 170, Paul's decision of 2026-09-02: the
client folder mixes folders Paul maintains by hand with folders the system
writes, and the parent marked the system's. It replaced a leading-underscore
scheme, rejected in the same amendment because "a prefix labels a folder and does
not protect one".

**Why it goes.** The same amendment records the fault it was given: the parent is
named after IntelliBooks and holds `Receipts\`, which Intellibills writes, and a
client without IntelliBooks gets a folder named after a product they do not have.
That was put to Paul on 2026-09-02 and he chose the name knowing it. On
2026-11-29 he reversed it.

**What replaces the job it was doing.** The one-writer table below, not a name.

**Where the children go.**

| Child | Goes to |
|---|---|
| Receipts | `Source Docs\{tax year}\Receipts\` |
| App Statements | `Source Docs\{tax year}\Platform statements\{platform}\` |
| Bank Statements | `Source Docs\Bank Statements\` |
| Other Attachments | `Source Docs\Other Attachments\` |
| Reports | `Capture Reports\`, renamed, see D7 |
| HMRC Summaries | `Workings\{tax year}\HMRC Summaries\` |
| Handover Pack | `Handover Pack\{pack date}\` |

**HMRC Summaries and Handover Pack are not marked as machine-written in their
names. Paul agreed, 2026-11-29.** Naming them after IntelliBooks would be the
fault removed from `Capture Reports` the same day, and amendment 170 already
found that a name does not protect a folder.

## D6. Folder paths become a firm setting

**Decision, Paul, 2026-11-29: a firm setting, not hard-coded constants.**

A new `client_folders` block in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json`,
beside `client_top_folder` and `client_copy_trigger`. Each value is a path
relative to the client folder, with `{tax_year}` and `{platform}` tokens.

**Why a setting and not constants.** The name is hard-coded in two codebases:
once in `config.py` and eight times as a bare literal in
`IntelliBooks-Desktop-v3.html`, which has no constant for it and does have
`SYS_DIR = "IntelliBooks"` for a different folder. `firms.json` is already read by
both products and IntelliBooks Desktop already writes it from the Firm Settings
card, so one value in one file is the only arrangement where the two cannot
drift. The consultant session argued for constants earlier the same day and
changed its mind on finding the eight literals.

**The guard.** The pipeline records the templates it last filed under and refuses
to start when the setting no longer matches, naming the migration script. Refuse
rather than guess, which is `client_top_folder`'s own rule.

**Two guard classes, and they behave differently.**

- **Pipeline-owned**: receipts, app statements, bank statements, other
  attachments. The pipeline wrote the files and holds a stored path to each, in
  `receipts.filed_path` and `statements.filed_path`. A changed setting breaks
  those paths, so refusing to start is right.
- **Desktop-owned**: HMRC Summaries, Handover Pack. The pipeline never wrote them
  and holds no path to them, so refusing to start over one would be refusing over
  a folder it cannot repair. A warning on the Settings page is the right level.

`Capture Reports` sits between the two: `capture_report.py` writes it and whether
it stores a path has not been checked.

**What the user may change.** The keys, the token names and the paths being
relative are fixed in code. The folder names and the depth are the firm's.
`{tax_year}` must be present where a branch is filed by year, but **its position
is not enforced. Paul, 2026-11-29: that should be left to the user.** Enforcing
level 3 would be the product dictating the firm's filing, which is the thing
`client_top_folder` exists to avoid.

## D7. Reports is renamed Capture Reports

**Decision, Paul, 2026-11-29.** `capture_report.py` writes capture reports into
what is today `Clients\{client}\IntelliBooks\Reports\`, with its own constant
`CLIENT_REPORTS_FOLDER_NAME = "Reports"` at line 75 of that file, not in
`config.py`.

`Intellibills Reports` was proposed and rejected the same day: it names the
folder after the product that writes it, which is the fault being removed from
the client IntelliBooks folder, and it would need renaming again when the
Intellibills and IntelliBooks folder rename exercise happens. `Capture Reports`
is what the script's own comment calls them.

No year folder below it, because a report's scope can be a `--from`/`--to` range
belonging to no tax year.

## D8. Sodium's filing settings, set as temporary Sodium folders

**Decision, Paul, 2026-11-29, and already applied in Sodium the same day.**

Sodium's Filing tab, Settings > Document Storage, had eight of its nine values
blank, which means the client's root folder, and one set to
`Document Requests/{{ Request.Code }}`. Each is now a named folder at the client
root:

| Kind | Storage folder |
|---|---|
| Information request uploads | `Request uploads/{{ Request.Code }}` |
| Generated documents | `Generated documents` |
| Saved form answers | `Form answers` |
| Form uploads | `Form uploads` |
| Signed proposals | `Signed proposals` |
| Signed engagement letters | `Signed engagement letters` |
| Client portal uploads | `Portal uploads` |
| Saved attachments | `Saved attachments` |
| Task uploads | `Task uploads` |

**Why top level and named by route, when every other decision here names a folder
for its contents.** These are temporary. Only one of the nine has
ever fired in Paul's tenant, information request uploads, and only on PHV Test.
A folder is made the first time a route needs one, so a route that never fires
creates nothing, and a folder appearing is the signal. Putting them under the
permanent parents was proposed and rejected by Paul the same day: the parent
hides the thing being looked for.

A folder that is part of the structure is named for what it holds. A folder that
exists to show which route a file came in by is named for the route, and it stops
existing once the answer is known.

**Same as storage is on for all nine. Paul, 2026-11-29**, on the reasoning that a
divergence between the storage path and the portal path should be a positive
decision rather than the default.

## The one-writer table

**Every folder has exactly one writer. This is what replaces the client
IntelliBooks parent, per D5.**

| Folder | Sole writer |
|---|---|
| `Source Docs\{year}\Receipts\` | Intellibills, `worker\client_copy.py` |
| `Source Docs\{year}\Platform statements\{platform}\` | Intellibills, `worker\client_copy.py`. Settled 2026-11-30 by D34 |
| `Source Docs\Bank Statements\` | Intellibills |
| `Source Docs\Other Attachments\` | Intellibills |
| `Capture Reports\` | Intellibills, `capture_report.py` |
| `Workings\{year}\HMRC Summaries\` | IntelliBooks Desktop |
| `Handover Pack\{pack date}\` | IntelliBooks Desktop |
| `Onboarding\` | `Scripts\onboarding-folder-adder.ahk` |
| the nine Sodium folders in D8 | Sodium |
| AML, Accountancy Bills, Accounts, Archive, Correspondence, Workings | Paul, by hand |

**The open item in that table.** Uber statements are written twice into the
client folder today, by two writers, and neither knows about the other:

- the parser's runner, on every successful run, to
  `Clients\{client}\Statements\{tax year}\uber\uber_{period_end}.pdf`, built on
  Paul's decision of 2026-11-12 17:01 to 17:05 and pushed as `db42295`;
- Intellibills, at Post, through the Attach Doc route, to
  `Clients\{client}\IntelliBooks\Receipts\{tax year}\`, on Paul's decision of
  2026-11-22 10:25, option A.

~~Counted on 2026-11-29 on Shaun Brzyski: 14 Uber statement PDFs in
`IntelliBooks\Receipts\2026-27\` alongside 46 receipt images, and the same 14 in
`Statements\2026-27\uber\`. Both are automatic and both will keep running. Which
writer stops is not decided.~~

**SETTLED 2026-11-30 BY D34: the parser stops. See D34.** The count above is also
out of date: the migration of 2026-11-29 moved Intellibills' copy out of
`IntelliBooks\Receipts\{tax year}\`. Listed on Paul's machine 2026-11-30 at 20:59,
Shaun Brzyski holds 14 files in
`Source Docs\2026-27\Platform statements\Uber\`, `Uber_2026-07-06.pdf` to
`Uber_2026-10-05.pdf`, and has no `Statements\` folder at all.

## Proposed, not decided

A short text file at the top of each machine-written folder saying what writes it
and that files should not be hand-filed there. Paul raised it on 2026-11-29 for
`Workings\`. Not decided: whether it goes in every machine-written folder, what
it says, and what writes it.

## D9. A README file in each machine-written folder

**Decision, Paul, 2026-11-29.** Supersedes the "Proposed, not decided" item above.

- `_Firm README.txt` for the firm user. The underscore puts it at the top of the
  listing in File Explorer; nothing reads the name.
- `_Client README.txt` is the name to use if one aimed at the client is ever
  written. None is written today.
- Written by the folder-creation script rather than by hand, so every client gets
  one and a single edit changes them all.
- Paul, 2026-11-29: do not over-condition these. They are a helpful file, not a
  mechanism.

**Capture Reports gets one first**, because the folder name does not carry its
purpose. It says what a capture report is, that it is the only place that shows
documents which failed extraction, were flagged as possible duplicates or were
discarded, the two scopes, and the command that produces one.

`Workings\` gets a shorter one: what writes `HMRC Summaries\`, and that the rest
of the folder is Paul's.

**Workings is not client facing.** The README there is for the firm user. The
earlier wording in this note, which assumed a client might read it, was wrong.

### The two texts, drafted 2026-11-29 by the consultant session

Read out of `capture_report.py`: its module docstring, `build_parser()` and
`scope_from()`. Not yet written to any client folder; the folder-creation
script writes them.

`Capture Reports\_Firm README.txt`

```
Capture Reports

A capture report lists everything Intellibills captured for one client and
what became of each document.

It is the only place that shows a document that failed extraction, was
flagged as a possible duplicate, or was discarded. IntelliBooks Desktop holds
only what was published to it, so none of those appear there.

Two scopes, and they select on different dates.

  A tax year selects on the document date. That is the accounting question:
  what belongs in that year's records.

  A range of dates selects on arrival. That answers "I sent it last week".

The report names the column it read and marks it in the table, so you do not
have to work it out.

To produce one, in PowerShell:

  cd C:\LastingImpact\receipt_capture
  .\.venv\Scripts\python.exe capture_report.py --client CLIENT_ID --tax-year 2026-27

  cd C:\LastingImpact\receipt_capture
  .\.venv\Scripts\python.exe capture_report.py --client CLIENT_ID --from 2026-11-01 --to 2026-11-30

One scope or the other, never both. CLIENT_ID is the client_id as it appears
in clients.json.

Intellibills writes this folder.
```

`Workings\_Firm README.txt`

```
Workings

IntelliBooks Desktop writes HMRC Summaries\ and nothing else in this folder.

Everything else under Workings is yours.
```

## D10. The Uber statement duplicate

**Decision, Paul, 2026-11-29: Intellibills writes one copy of each Uber
statement into the client folder, as an App Statement. The parser writes none.**
This closes the open item in the one-writer table above.

### What is wrong today

Two automatic writers, neither aware of the other, at two different moments:

- the parser's runner, when the statement is parsed, to
  `Clients\{client}\Statements\{tax year}\uber\uber_{period end}.pdf`, built
  2026-11-12 and pushed as `db42295`;
- Intellibills, at Post, to `Clients\{client}\IntelliBooks\Receipts\{tax year}\`,
  from Paul's decision of 2026-11-22 10:25, option A.

Counted 2026-11-29 on Shaun Brzyski: 14 statement PDFs in
`IntelliBooks\Receipts\2026-27\` beside 46 receipt images, and the same 14 in
`Statements\2026-27\uber\`.

### Why it files as a receipt today

`uberAttachStatement()` hands the PDF to `writeAttachedDocument()`, the Attach
Doc route built 2026-09-11. Its message carries `receipt_id`, `client_id`, the
four transaction fields, `filename`, `attached_by` and `attached_at`, and no
kind, platform or week ending, because document kinds did not exist until step
10br on 2026-11-27. `record_attached_document()` therefore writes a `receipts`
row with status `bank_attachment` and makes no copy; the copy is made at Post by
`_apply_attached_note()` through `copy_for_published_receipt()` and
`write_client_copy()`, which hard-codes the receipts folder and the date,
supplier and amount name.

**`bank_attachment` is a status meaning attached to a bank line, not the
document kind `bank_statement`.** The two are one word apart and mean different
things.

### The change

1. `uberAttachStatement()` passes `kind` of `app_statement`, `platform` of
   `uber` and the week ending. It already holds all three, and builds today's
   filename from `period_start` and `period_end`.
2. `writeAttachedDocument()` carries them on the message and
   `parse_attached_message()` accepts them.
3. `record_attached_document()` hands a kinded document to `record_attachment()`
   in `worker\attachments.py` rather than writing a `bank_attachment` row. That
   function's App Statement branch already works out
   `statement_destination(folder, determine_tax_year(week_ending), platform,
   week_ending, suffix)`, places the file and writes a `statements` row with
   `filed_path` set to it.
4. The parser's runner stops copying to
   `Clients\{client}\Statements\{tax year}\uber\`.

### Steps 1 and 2 are built, 2026-11-30

**The Desktop half, by the consultant session**, in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
backup `IntelliBooks-Desktop-v3.html.bak-before-d10-desktop-half` in `App\Backups\`.

- `writeAttachedDocument(t, file, doc)` takes an optional third argument. Without it
  the message is exactly what it was, so Attach Doc on the Bank Transactions tab is
  unchanged and still files as a receipt, which is right for a document attached by
  hand. With it the message carries `kind`, `platform` and `week_ending`.
- **All three are refused before the document is written, not after.**
  `parse_attached_message()` raises on a kind with no platform or week ending, and a
  message that fails there leaves the PDF in `Intellibills\Attached\` with nothing
  coming to collect it. The platform list is `ATTACHMENT_PLATFORM_LABEL`'s own keys
  rather than a second copy of `config.APP_STATEMENT_PLATFORMS`.
- `uberAttachStatement()` passes `app_statement`, `uber` and the statement's period
  end, cut to ten characters, and refuses with a sentence if that is not a
  `YYYY-MM-DD` date. **The stored platform stays lowercase**: the capitalisation of
  D13 is a folder and filename matter and belongs to the pipeline.

**It can land before or after Claude Code's half.** `parse_attached_message()` ignores
keys it does not know, which the brief records as deliberate for this reason. Until
the pipeline half lands, the three keys travel and are ignored, and a statement still
files as a receipt.

**Not proved on Paul's screen.** The proof is `node --check` on the whole script block
with a negative control, and both functions driven directly over 29 cases in node with
five mutations, each caught.

### Why this and not the alternatives considered

- **A flag on the attach message saying a copy already exists.** Rejected: a new
  rule invented to keep the wrong route working.
- **Setting `receipts.filed_path` to the parser's file.** Rejected after reading
  the uses: `_delete_the_client_copy()` in `worker\resolution\service.py` deletes
  whatever `filed_path` names, so Intellibills would delete the parser's file on
  a discard or detach. `filed_path` means "this system wrote a copy here and may
  move or delete it", not "a copy exists somewhere".
- **Removing `BANK_ATTACHMENT_STATUS` from the copy gate.** Rejected: it would
  reverse amendment 322, a deliberate decision proved live on 2026-09-11, to fix
  a mistake made on 2026-11-22.
- **Reversing option A entirely.** Rejected by Paul: he wants the duplication
  reversed and not the rest of what 22 November gave.

### Consequences accepted

- **The copy is written when the statement is attached, not at Post.** The
  attachment kinds file on arrival, Paul's decision of 2026-11-27.
- **F16, `client_copy_trigger`, stops applying to platform statements.**
  `worker\attachments.py` never reads that constant. Enumerated 2026-11-29:
  it is read only in `worker\client_copy.py`, `worker\resolution\service.py` and
  `app.py`. F16 is `post` in `firms.json` today.
- **A platform statement is therefore always filed into the client folder, and
  there is no setting to stop it. Paul, 2026-11-29: that is what he wants.**
- The transaction keeps `docId`, `docName` and `docAt`, so the bank row still
  shows Document attached with View and Detach. The archive copy is unaffected.
- The `attached` note still arrives at Post and will find no `receipts` row to
  act on. To be handled when this is built.

## D11. Which top-level folders are divided by tax year

**Decision, Paul, 2026-11-29.**

| Folder | Year level |
|---|---|
| Accounts | yes |
| Source Docs | yes, and it is level 3 (D3) |
| Workings | yes, with `HMRC Summaries` below it (D5) |
| AML | no |
| Accountancy Bills | no |
| Archive | no |
| Capture Reports | no (D7) |
| Correspondence | no |
| Signed engagement letters | no |
| Signed proposals | no |
| Handover Pack | no, a pack date below it instead (D5) |
| Onboarding | no |

## D12. No folder is shared with the client portal

**Decision, Paul, 2026-11-29: no folder gets Share all.** This closes open item 3
above.

**Why.** Sharing a folder projects that folder's own storage path into the
portal, cascades to everything below it, and cannot be excluded below, so the
portal tree would start as a copy of the storage tree. A folder also cannot be
moved in Portal View; only documents can. So a shared folder forces the storage
shape on the client and leaves file-by-file dragging as the only way out of it.

**What replaces it.** The reconciling script of D1 does the whole job per
document, with three endpoints read on 2026-11-29 in Sodium's Client - Documents
operations list:

- `POST /tenants/{tenant}/clients/{client}/clientdocument/bulk-track-external`,
  Bulk Track External Files, which creates document records for files that
  already exist in the storage provider. This is what turns the files
  Intellibills writes into Sodium documents.
- `PUT .../clientdocument/portal-folder`, Move Documents to Portal Folder.
- `PATCH .../clientdocument/portal-visibility`, Set Documents Portal Visibility.

The portal tree is therefore whatever that script decides, and it carries no
obligation to resemble the storage tree.

**Consequence for the folder-creation script.** It stays a local script. It
creates folders and writes the README files, and it makes no Sodium API call,
because there is no share to set.

## The list

Not decided. None of these blocks the work now in hand unless the note says so.

1. **The inside of `Archive\`.** Archiving a year means moving
   `Source Docs\{year}\`, `Accounts\{year}\` and `Workings\{year}\`. Whether
   they land as `Archive\{year}\Source Docs\` or `Archive\Source Docs\{year}\`
   decides how the move is written. First matters when a year is archived.
2. **Shaun Brzyski's existing files.** The 36 loose files at his client root, the
   four subfolders under `Onboarding\` holding duplicated receipts,
   `Claude outputs\`, and the two years under `IntelliBooks\Receipts\`. What
   moves where. **This one does block**: the migration cannot run without it.
   If any of them go to `Archive\`, item 1 comes forward with it.
3. **Renaming the Intellibills and IntelliBooks folders so each is unique.**
   There are four things called IntelliBooks: the practice folder, the folder
   inside each client folder, `C:\IntelliBooks\` holding Fava and the ledger,
   and the browser app. Paul, 2026-11-29: a separate exercise, for another time.
4. **Collapsing the nine Sodium folders of D8** once it is known which
   routes actually fire, and giving the survivors permanent names.
5. **Whether a document moved to another portal folder keeps that path when new
   documents arrive in the folder it came from.** One test on PHV Test. It
   decides how often the reconciling script of D1 has to run.

## D13. The platform folder is capitalised

**Decision, Paul, 2026-11-29: `Uber`, not `uber`. His practice is to
capitalise.**

`statement_destination()` in `worker\filing.py` composes the folder from the
stored `platform` value, which `config.APP_STATEMENT_PLATFORMS` constrains to
`("uber", "bolt", "freenow")`, so the code produces lowercase. The pipeline needs
the same display map IntelliBooks Desktop already has as
`ATTACHMENT_PLATFORM_LABEL`: uber to Uber, bolt to Bolt, freenow to FreeNow.

**Nothing is at risk while this waits.** Windows does not distinguish the two,
and `mkdir(exist_ok=True)` uses whichever folder already exists. The reason to
fix it is that otherwise the case is decided per client by whoever or whatever
made the folder first, so it would be `Uber` on some clients and `uber` on
others.

## D14. The platform statement filing of Shaun Brzyski's existing 14 statements

**Decision, Paul, 2026-11-29.**

```
keep    Clients\Shaun Brzyski\Statements\2026-27\uber\uber_2026-10-05.pdf   14 files
delete  Clients\Shaun Brzyski\IntelliBooks\Receipts\2026-27\
        2026-10-05_uber-weekly-statement-week-from-28092026-to-05102026_974.10.pdf
        and the other 13 like it
move    the kept 14 to
        Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\
rename  the kept 14 to Uber_{week ending}.pdf
```

**Why the parser's copies are the ones kept.** Their names already match what
`statement_destination()` produces, `{platform}_{week_ending}`. The 14 in
`IntelliBooks\Receipts\2026-27\` carry the receipt-style name composed from
date, supplier and amount, which has no place in the new structure.

**Extends D13: the capitalisation applies to the filename as well as the
folder.** So the pipeline's display map is applied wherever the platform value
is used to compose a path, and the kept files are renamed from
`uber_2026-10-05.pdf` to `Uber_2026-10-05.pdf`.

**The 14 being deleted each have a `receipts.filed_path` naming them.** Deleting
the files by hand would leave 14 stored paths pointing at nothing. They go
through the system's own delete, which removes the client copy and clears the
path, or the migration clears them.

### D14a. The kept files get `statements` rows before D10 is built

**Decision, Paul, 2026-11-30, option A of three.** The 14 kept files are
backfilled into the `statements` table before the attach route starts filing App
Statements.

**The problem it answers.** The 14 were moved and renamed by hand, so no
`statements` row points at any of them and the pipeline does not know those weeks
are filed. Once D10's attach route is live, attaching one of those weeks again
files a second copy beside the first instead of refusing, which
`statement_destination()` would name `Uber_{week ending}-2.pdf`.

**The two rejected the same day.** Building D10 first and clearing up the
duplicates afterwards, which makes work to undo work. And deleting the 14 now and
letting the attach route refile them from the archive at the next Post, which
throws away files that are already correctly named and placed.

**It is briefed, not built.** Section 4 of
`PROMPT_claude_code_2026-11-29_uber_statement_files_as_an_app_statement.md`, added
2026-11-30. The brief states no counts and asks for every one to be taken again,
and it asks five questions rather than answering them: where the archive copy of
each PDF is, what to do if one has none, what `source` and `status` carry, whether
`filed_path` points at the client folder copy, and whether a hash check already
refuses the duplicate without any of this.

## D16. The delivery log after the folders move

**Decision, Paul, 2026-11-29: the migration appends a line per moved document
giving its new path. The old lines stay.**

### What the problem is

`IntelliBooks\Delivery\{client_id}.log`, composed by `_delivery_log_path()` in
`worker\client_copy.py`, records each client folder copy as it is written.
Claude Code counted 61 lines in `Client_007.log` on 2026-11-29, whose
`document_path` reads `IntelliBooks/Receipts/2025-26/...` once and
`IntelliBooks/Receipts/2026-27/...` sixty times.

It is a fourth store of client folder paths, and the brief named only three,
the `filed_path` columns on `receipts`, `statements` and `attachments`. After
the migration's `--write` every one of those 61 lines names a path that no
longer exists, so the step 10au reconciliation would report every delivery
missing.

### Why appending, and not rewriting

The log is append-only by rule 1 of `CLAUDE.md`, and each line was true on the
date it was written. Rewriting history to match a later folder layout would
destroy the only record of where a document actually sat when it was
delivered, which is the question the log exists to answer.

### What was rejected

**Leaving the log alone.** It is the cheapest option and it leaves the
reconciliation reporting 61 false misses, which is a check that stops being
read.

**Rewriting the 61 lines in place.** Rejected on the append-only rule above.

### What this leaves open

The shape of the appended line is not decided here. It is Claude Code's to
settle from the existing writer and from what the step 10au reconciliation
reads, and to state in its report. It has read both; the consultant session
has read neither, and has no access to the `IntelliBooks\Delivery\` folder.

## D17. The tax year label in a folder name is a firm setting

**Decision, Paul, 2026-11-29.** Two decisions in one, taken together because the
first on its own would not have given him what he asked for.

### D17a. A placeholder is a whole folder name

`{tax_year}`, `{platform}` and `{pack_date}` each have to be a complete folder
name in a `client_folders` template. `Source Docs\{tax_year}\Receipts` is
allowed. `Source Docs\YE {tax_year}\Receipts` is not.

**Why.** The two products disagreed. The pipeline's reader accepted a token
embedded in a folder name. Of the consultant session's two halves in
`IntelliBooks-Desktop-v3.html`, the write path accepted one and the read path
did not, so a template like `YE {tax_year}` would have filed receipts into a
folder the app could never read back. Found by Claude Code on 2026-11-29 by
reading both files, and the consultant session had written both halves without
noticing they disagreed.

**Why this way round, rather than teaching both to match inside a folder name.**
One validation rule in one place against a reverse-matching rule in two
codebases. D6 chose a setting over constants for the same reason.

**What it does not take away.** Where `{tax_year}` sits is still the firm's, D6.
Only its sharing a folder name with other text is refused.

### D17b. A `tax_year_format` firm setting

A new key beside `client_folders` in `firms.json`, deciding how `{tax_year}`
renders. Three values, for a tax year beginning 6 April 2026:

| Value | Renders | Matches back |
|---|---|---|
| `short` | `2026-27` | `^(\d{4})-(\d{2})$` |
| `long` | `2026-2027` | `^(\d{4})-(\d{4})$` |
| `ye` | `YE 2027` | `^YE (\d{4})$` |

`short` is the default and is what every client folder holds today.

**Why a setting rather than three tokens.** Paul, 2026-11-29: he wants
`2026-27`, `2026-2027` and `YE 2027` all to work. Under D17a a folder name is
exactly what the token renders, so `YE 2027` can only come from the token
rendering it. Three tokens would have meant embedded text, which is what D17a
refuses.

**It changes the folder name and nothing else.** `determine_tax_year()` in
`worker\filing.py` and `taxYearFor()` in `IntelliBooks-Desktop-v3.html` keep
returning `2026-27`, which stays the canonical form in the database, in the
books and on screen. The setting is applied where a tax year is written into or
read out of a path, and nowhere else.

**It is pipeline-owned under D6's guard.** Changing it changes every filed path,
so the pipeline records it beside the templates, refuses to start when it no
longer matches, and the migration moves the folders and repoints the stored
paths. It is not a setting to flip once documents are filed.

**One thing to watch in Desktop.** `TAX_YEAR_LABEL`, `/^\d{4}-\d{2}$/`, is used
for more than folder names. Only the folder read path takes the new matcher.

### Open, to be settled when the settings changes are built

~~**The two products disagree on an invalid `tax_year_format`.**~~ **CLOSED the
same day, Paul's decision, 2026-11-29, after Claude Code showed the hole was
live rather than parked.** Locking the card stops the value being chosen on
screen and does not stop it being hand-edited into `firms.json`. With a bad
value the pipeline refuses to start, which is safe, and IntelliBooks Desktop
went on writing an HMRC summary into a `2026-27` folder while the setting said
something else, so the file landed where nobody would look for it.

**`taxYearFolderLabel()` now refuses to name a tax year folder while the value
is not one of the three, and says nothing was written.** `exportHMRC()` already
catches it and shows the message. **Reading is deliberately unchanged**:
`taxYearFormat()` still falls back to `short` when a folder is read back, so
Archived periods and the delivery check still draw rather than failing.

One place writes a tax year folder, `exportHMRC()`, enumerated from every call
of `clientFolderParts()` and `clientFolderYearDirs()` in the file. The handover
pack uses a pack date, not a tax year. The cost, accepted: the HMRC export stops
working until the setting is fixed, where it used to work and misfile.

Two other pieces are parked with it, from the same conversation. **The guard's
message names `migrate_2026_11_29_client_folders.py` and does not say how to run
it**, which assumes the reader knows it is a Python script in the repository,
that it needs the virtual environment, that running it plain does nothing and
that `--write` is the part that counts. **And the card cannot run the
migration**: the three things have to move together, the app can reach folders
but never writes the pipeline's database, and the guard's record sits outside
the practice folder so the app cannot even read whether the pipeline is
currently refusing.

The eight controls on the Client folders card are disabled until this is done.
`CLIENT_FOLDERS_LOCKED` in `IntelliBooks-Desktop-v3.html` lifts the lock.
## D18. The whole Client folders settings group is parked to the end

**Decision, Paul, 2026-11-30.** The four items under D17's open list, being the migration
commands panel, the confirmation before Save, the guard's message and the lifting of
`CLIENT_FOLDERS_LOCKED`, go to the back of the queue with the section 18 work and are dealt
with last.

**His reasons, in his words:** "The client folders are set. I am not going to change anything.
Until we deal with this. This is time-consuming work. That is why I have postponed it, because
I need to move."

**What this is not.** It is not a doubt about the structure. The client folders are built,
migrated and checked on disk, amendments 644 to 647. It is a decision about when the settings
that would change them become usable, and the answer is not yet.

**One of the four is already built, and Paul has not seen it.** The migration commands panel
was built on 2026-11-30 before this decision was taken, in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
backup `IntelliBooks-Desktop-v3.html.bak-before-client-folder-commands` in `App\Backups\`.
It shows only when a pipeline-owned template or the tax year format has changed from the saved
value, so while the lock is on it is dormant and nothing on screen is different. **The
consultant session built a parked item without checking it was still parked, and says so here
rather than leaving the next session to find a panel nobody asked for.** Paul chose to leave it
in place rather than revert it.

**When this group comes back, it is presented from the beginning.** Paul's instruction,
2026-11-30: he has not read what was written about it on the day, so a session that reaches
this point starts by setting out what the four items are and what each one changes, and does
not assume he remembers this.

**What still has to be true before the lock can lift**, and it is one item rather than a list:
the folder-creation script of D9 and D12 has not been written, so a client folder gets only the
top-level folders somebody made by hand. Counted on 2026-11-30: Shaun Brzyski has ten of D2's
twelve, with `Capture Reports\` and `Handover Pack\` absent.

## D19. The folder-creation script is cancelled, and the folder that is written explains itself

**Decision, Paul, 2026-11-30.** D9's folder-creation script and D12's note that it
stays local are both superseded. There is no folder-creation script.

**Why.** D9 and D12 were written on 2026-11-29, before anyone had established what
creates a client folder. Established on 2026-11-30, by reading the code:

- **The pipeline** creates what it needs. `statement_destination()` and
  `attachment_destination()` in `worker\filing.py`, and `write_client_copy()` in
  `worker\client_copy.py`, each call `mkdir(parents=True, exist_ok=True)`.
- **IntelliBooks Desktop** creates what it needs. The HMRC summary export and the
  handover pack both call `getClientDir(parts, true)`, which opens every level with
  `{create:true}`.
- **Sodium** creates what it needs, and the proof is in the client folders:
  `Clients\PHV Test\Document Requests\` and the ten request folders below it were
  made by Sodium as the requests were raised, from the one Filing value that is set.

**So a script that creates the folders in advance creates empty folders.** Paul,
2026-11-30: in File Explorer you cannot tell an empty folder from a full one
without opening it.

**What survives, and only this.** `Capture Reports\_Firm README.txt`, because the
folder name does not carry its purpose and nothing on any screen mentions a capture
report. **It is written by `capture_report.py` itself**, the first time it writes a
report into that folder, which is option three of three put to Paul.
`PROMPT_claude_code_2026-11-30_capture_report_readme.md` carries it, written and not
issued.

~~**Open: the `Workings\_Firm README.txt` of D9.** By the same logic it would be
written by IntelliBooks Desktop's HMRC summary export, which is the one thing that
writes under `Workings\`.~~ **DROPPED, Paul, 2026-11-30.** There is no
`Workings\_Firm README.txt` and nothing is to write one. `Capture Reports\` keeps
its README because the folder name does not say what the folder is for; `Workings\`
says what it is.

## D20. A button to produce a capture report, parked to the end

**Decision, Paul, 2026-11-30: on the list to be dealt with at the end**, with the
client folder settings group of D18.

**The problem.** Nothing prompts anyone to run a capture report, and it is the only
place a document that failed extraction, was flagged a possible duplicate or was
discarded can be seen. `capture_report` appears nowhere in `app.py` or the twenty
modules under `worker\`, so nothing runs it but a person at a command line.

**Two routes, neither chosen.** A button in IntelliBooks Desktop cannot run a
program, because the app is a page in a browser with a folder handle. So either the
app writes a note into `Intellibills\Resolutions\` and the pipeline runs the report
on its next poll, which is the route the app already uses for everything it asks the
pipeline to do; or an item goes on `action-picker.ahk`, which runs it at once and
changes neither product. The second is much smaller.

## D21. Platform statement duplicates, and the backfill's effect on the 14 receipts

**Four decisions, Paul, 2026-11-30**, taken one at a time after Claude Code's report
`2026-11-29_REPORT_claude_code_uber_statement_as_app_statement.md`.

### D21a. A second file for a week already filed replaces the first

**The case.** A different file, not the same bytes, for a client, platform and week
that already has a row in the `statements` table. The two hash checks do not see it,
because different bytes match no hash, and nothing compares client, platform and
week. Today it files beside the first as `Uber_{week}-2.pdf`.

**~~Refuse it.~~ Decided and then reversed the same hour. REPLACE IT.** Paul's
reasoning, in his words: "If I had sent the same one in error, having one replace the
other would not be a problem. So we still only have one file. But we don't assume the
second one sent an error... And if it's sent deliberately, then its purpose is
fulfilled." The case he has in mind is a second, clearer copy of a statement he can
read more easily, sent on purpose.

**What replace means.** The new file is filed, the existing `statements` row is
updated to point at it, and the earlier copy goes from the client folder. One file
per week, always the newest. **The archive keeps both**, because nothing is ever
deleted there. The bank transaction keeps the same id, so View opens the newer copy.

**No figure moves.** The books take their figures from Import Uber Weeks, which reads
the Uber parser's own output and not this PDF. The filed copy is evidence.

**Byte-identical is unchanged** and stays refused by the two hash checks.

### D21b. The backfill sets the 14 receipts to `reclassified`

**The case.** Shaun Brzyski's 14 Uber statements are 14 `receipts` rows with status
`bank_attachment`, from before document kinds existed. The backfill gives each a
`statements` row. The question was whether the old row changes.

**Decided: set them `reclassified`**, which is what `_receipt_to_attachment()`
already does when a receipt turns out to be a document.

**Why, and this reversed the recommendation.** Claude Code said nothing reads the
difference. One thing does, and it was found by reading `capture_report.py` rather
than taking that: a capture report prints a sentence per document from its status.
`bank_attachment` prints "Attached to a bank transaction: handed over from the books
as evidence, so it is never read or published on its own." `reclassified` prints "Not
a receipt: on a later look it turned out to be a statement or another document."
The second is the true one, and the capture report is the only place these documents
are described in words.

### D21c. A byte-identical re-attach is logged, and the id is pointed at the document already filed

**The case.** The same PDF attached twice, byte for byte. As built, the message goes
to `Intellibills\Attached\failed\` with an ERROR, and the `attached` note at Post
then fails too, because the transaction names an id the pipeline never recorded. One
mistake leaves two files in failed folders.

**Decided: neither loud nor silent.** The refusal is logged, and the pipeline points
the duplicate id at the document already filed, so the `attached` note at Post is
answered and the bank line is right.

**Why not log only, which is where Paul started.** IntelliBooks Desktop mints the id
and sets `docId` on the transaction **before** the pipeline sees the message. So a
quiet refusal leaves the bank line claiming a document the pipeline has no record of,
with nothing anywhere saying so, which is this project's commonest shape of fault.
Logging alone leaves that; pointing the id at the filed document removes it.

### D21d. The `statements` table is renamed, and it is parked

**Decision, Paul, 2026-11-30: rename it `platform_statements`, and do it at the end**
with D18 and D20, not now. His reason: bank statements are coming, and one table
called `statements` that never holds a bank statement will be read wrongly.

**Counted, not estimated.** The table name appears **14 times in SQL** across the 44
production Python files: 9 in `worker\database\repository.py`, 4 in
`backfill_2026_11_30_app_statements.py`, 1 in `worker\database\schema.py`. The bare
word appears in 15 files and 79 times, but the rest is the `filed_path` column,
function names such as `save_statement()` and `statement_destination()`, docstrings,
and the `App Statements` folder name, none of which the rename touches. **The tests
were not counted**, and they are the other half.

**Estimated at about 3% of the remaining work**, low to medium confidence, with all
the uncertainty in the tests. It is cheapest before `--write`, while the table holds
one row.


## D22. The reconciling script of D1 runs by hand first, then daily

**Decision, Paul, 2026-11-30.** Build it so one command runs it, and so the same
command can be put on a timer. Paul runs it by hand until he trusts it, then it
goes on a daily timer. Same pattern as the Sodium workflow steps, which start in
manual mode and are switched to automatic once trusted.

**What the choice changes.** Only how long a client waits to see a new receipt in
the portal. Daily means up to a day. Nothing else in the design depends on it.

## D23. What decides whether a client sees a file: the folder it is in

**Proposed by the consultant session, 2026-11-30. Not decided. It blocks the
reconciling script of D1.**

The script walks the client folder, so it knows every file's storage path. The
proposal is that the path is the only thing that decides. Nothing about the file
itself is read: not its name, not its type, not its date.

The rule is a table held in one place, outside the script, so that changing what
clients see is an edit to the table:

| Folder in storage | Client sees it | Shown in the portal as |
|---|---|---|
| (to be filled in by Paul) | | |

A file in a folder on the table is tracked, made visible, and given the portal
path the table names. A file anywhere else is left untouched.

**Open, for Paul.** Which folders go on the table, and what each is called in the
portal.

## D24. Sodium's share record on Shaun Brzyski is removed

**Done, 2026-11-30, on Paul's instruction.**

Sodium held one shared folder record for `shaun_brzyski`: code `202627`, storage
and portal path both `Statements/2026-27`. No folder of that name exists anywhere
in his client folder, at any level, and `Statements` is not one of D11's
top-level folders. Asking Sodium to list the record's stored folder id returned
HTTP 400. How the record was created is not known; Paul does not remember making
it.

`DELETE .../clients/shaun_brzyski/shared-folders/202627` returned 204, and the
shared folder list for that client then returned an empty list. He is back in
line with D12.

**Not established.** Whether the 400 proves the folder id is dead, or whether the
folder path sent with it was simply wrong. It was not retried other ways, because
a successful read inside a shared folder tracks the files in it and shows them to
the client.

## D25. The same document attached to more than one transaction

**Decision, Paul, 2026-11-30: do it now, with D21c's pointer. Not parked.**

**The scenario.** An insurance instalment schedule is one PDF and the evidence for
twelve monthly direct debits. Paul attaches it to each of the twelve transactions.
The same shape arises when one receipt is the evidence for both halves of a split
transaction.

**What happens today**, read 2026-11-30 in `IntelliBooks-Desktop-v3.html` and
`worker\client_copy.py`. Each attach is a brand new document: its own `docId`, its
own file written into `Intellibills\Attached\` as `{docId}_{docName}`, its own
`receipts` row, and at Post its own copy into the client folder. The copy gate
lets `bank_attachment` through and its "already copied" check reads `filed_path`
on that row alone, so twelve rows file twelve copies. Nothing records that it is
one schedule. `attachDocument()` refuses a second document on one transaction;
nothing refuses one document on a second transaction.

**The decision.** The Attach Doc route with no `kind` uses the `pointed` event
Claude Code built for D21c on 2026-11-30.

1. The attach is made as now. Nothing changes in how Paul works.
2. Intellibills finds it already holds those bytes for that client.
3. Nothing new is filed: no second `receipts` row, no second client folder copy.
4. A `pointed` event records that the new id means the first record.
5. At Post the second line's `attached` note is answered through the pointer, as
   it already is for documents.
6. Both transactions show the document, and View opens it from either.

**Detach on a pointed line.** It clears the line in IntelliBooks Desktop and sends
no resolution note. The document stays, because the other lines rely on it.
Detach on the line holding the first record behaves as it does today. Without
this, the note would land in `Resolutions\failed\`, because the discard path does
not follow pointers: `apply_resolution_note()` in `worker\resolution\service.py`
asks `_attached_note_for_a_document()` only when the action is `attached`.

**Why this and not a new design.** The pointer, its event and the note handling
already exist and were built this morning. This extends them to one more route.
Nothing on the Uber statement route changes, so the batch is unaffected.

**Corrections the consultant session owes this entry.** It twice wrote a
requirement Paul had not stated, first "one document, several bank lines", then a
framing about copies in the client folder, and twice proposed parking the matter
when Paul wanted it dealt with.

## D26. The republish log line after a replacement

**Decision, Paul, 2026-11-30: do it.** Flag F1 of Claude Code's report of
2026-11-30.

**What is wrong.** `_warn_if_already_published()` at line 567 of
`worker\publish.py` is called by `publish_receipt()` at line 636 before every
publish, with no condition. Its WARNING names one cause: "an auto-retry that turns
a failed receipt into an ok one has to reach IntelliBooks a second time." A
replacement under D21a is not that, so every replacement logs a warning whose
stated reason is false. `publish_document()` at line 523 of
`worker\attachments.py` reaches it through `publish_receipt()`.

**The change.** `publish_receipt()` and `publish_document()` take an optional
reason. With no reason the WARNING is exactly as today and nothing else changes.
With a reason, one INFO line instead, reading "republished: the file was
replaced".

**Why now rather than at the end.** Paul reads `run.log` to see what a run did. A
log carrying a warning he has to discount is a log he stops reading, and the Uber
statement batch is about to produce them.

**Watch when briefing.** `publish_receipt()` is also called from
`worker\resolution\service.py` at line 3114. That call must be left untouched.

**EXTENDED 2026-11-30, Paul: a change of kind that does not replace gets a reason too.**
Flag F3 of `2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`. D26 as first
decided covered the replacement only, so a plain change of kind still republished under
the auto-retry WARNING, whose stated cause it is not. The reason is "the kind was
changed". Same rule as above: with no reason the WARNING is word for word as it is
today, and the call in `worker\resolution\service.py` stays untouched.

**FIVE ROUTES, NOT ONE, AND THE AUTOMATIC RETRY IS ONE OF THEM. Paul, 2026-11-30.**
F3 named the end of `_apply()`. Claude Code read the routes and found five, because
`list_publish_events()` reads every destination, so an id that landed as a receipt and is
then published as a document is a republish too. The five: the end of `_apply()`;
`_receipt_to_attachment()`; `reclassify_failed_receipt()`; `publish_receipt_moved()`; and
the receipt's own item through `process_extraction_result()`, set only by
`_change_to_receipt()` in `app.py`. **The question put to Paul was whether the third, the
automatic retry, counts as a change of kind. It does.** The WARNING's stated cause is "an
auto-retry that turns a failed receipt into an ok one", and that route turns a failed
receipt into a DOCUMENT, so the stated cause is still false there, which is the whole
reason D26 exists. D28 already treats that route as a change of kind, so splitting the two
would make one route a change of kind for filing and not for logging.

## D27. A byte-identical attach whose bytes are already a receipt stays loud

**Decision, Paul, 2026-11-30: leave it loud.** Flag F2 of Claude Code's report of
2026-11-30.

The message goes to `Intellibills\Attached\failed\` and the `attached` note at
Post then goes to `Intellibills\Resolutions\failed\`. Pointing a document id at a
receipt would put a receipt where a document is expected. A receipt holding those
bytes means something is wrong, and `failed\` is where Paul wants to see it.

**Consequence for the batch.** Until the backfill's `--write` has run, Shaun
Brzyski's 14 statements are receipts of exactly this kind, so attaching one in
IntelliBooks Desktop before `--write` fails in both folders. `--write` comes
before the batch.

**Raised, and it waits until after the batch.** One cause produces two things to
clear, in two folders, and the second is a bare "No receipt matches this note"
that does not mention the refused attach. Giving that note a reason naming the
refusal changes no behaviour.

## D28. A change of kind into an App Statement replaces a week already filed

**Decision, Paul, 2026-11-30: yes, D21a covers a change of kind.** Flag F4 of
Claude Code's report of 2026-11-30.

Today `apply_change_kind_note()` and the two receipt-conversion routes file the
converted file beside the first as `-2`, which is the second copy D10 removes
arriving by another door.

**How it works, which is D21a unchanged.**

- The `statements` row for that week keeps its id, so a bank line pointing at it
  still finds it.
- The converted file replaces the filed file. D21a's rule is one file per week,
  always the newest.
- The earlier client folder copy goes, the new copy takes the plain
  `Uber_{week}.pdf` name, the archive keeps both files.
- The converted receipt's id is pointed at the kept row.

**Which row survives, which Claude Code asked.** The one already filed. It holds
the `statements` row and the client folder copy, and its id is the one bank lines
already use.

**Why one rule.** D21a, D21c, D25 and this are the same mechanism: a week holds
one file, the newest, under the id it already had.

## D29. The discard path does not follow a pointer

**Decision, Paul, 2026-11-30: agreed, the discard path follows a pointer.**
Raised by the consultant session answering flag F5.

`apply_resolution_note()` in `worker\resolution\service.py` asks
`_attached_note_for_a_document()` only when the action is `attached`. A
`discarded` note goes straight to `_receipt_for_note()`, which looks for a
`receipts` row by id. An id that was pointed has no row and no document of its
own, so the note returns `not_found` and goes to `Resolutions\failed\`.

**Where that bites.** `uberUndo()` in `IntelliBooks-Desktop-v3.html` writes a
`discarded` note for every `docId` in the week it undoes. After a D21a
replacement the week's bank line holds a pointed id, so Undo import on that week
leaves a note in `Resolutions\failed\` and the document still filed.

D25 removes the Detach case, because Detach on a pointed line sends no note.
Undo import is not covered by it.

**What it does.** `discard_receipt()`'s entry follows a pointer the same way the
attached note does, and discards the document it points at.

**Checked, and it is not the problem.** `viewAttachedDocument()` finds the file by
`docName` in `Intellibills\Attached\` and `Attached\processed\`, never by id and
never in the archive or the client folder, so View works on a pointed id.
`postTxn()`, `bulkPost()` and `reportAttachedAfterPost()` send an `attached` note,
which does follow the pointer.

## D30. Readiness of the Uber statement batch

**Checked by the consultant session, 2026-11-30, at Paul's instruction. Not a
decision. Recorded so the check does not have to be made again.**

**The goal.** One batch of Shaun Brzyski's Uber statements taken through every
step, from the email arriving to the transaction posted. Paul set this on
2026-11-30 and parked everything that does not serve it.

**How the statements arrive.** Shaun sends them on WhatsApp. Intellitax's own
WhatsApp router forwards them to the pipeline's mailbox as email. **They arrive as
PDFs**, Paul, 2026-11-30, asked directly. The consultant session had suggested they
might be pictures, inferring it from the word WhatsApp and from the `.jpeg`
statements in `Clients\Shaun Brzyski\Onboarding\Uber images\`, and was wrong to.

**What was read**, 2026-11-30: `app.py`, `worker\attachments.py`,
`worker\app_statement_period.py`, `worker\client_copy.py` and
`IntelliBooks-Desktop-v3.html`, with three folder listings on Paul's machine.

| Step of the path | State |
|---|---|
| The email arrives and the pipeline takes it in | Built |
| The classifier decides it is not a receipt and names the platform | Built |
| The week ending is read off the Uber PDF | Built. `uber_week_ending()` refuses anything that is not a `.pdf`, with a reason written for the Documents tab. On this route the file is a PDF, so it does not fire |
| A `statements` row is written and the file is filed under `Source Docs\{tax year}\Platform statements\Uber\` | Built |
| A second file for a week already filed replaces it | Built 2026-11-30. ~~`record_attachment()` is called with `replace_same_week=True` on both arrival routes~~ **Corrected 2026-11-30 by the consultant session: the substance holds and the count did not. `record_attachment()` has SIX call sites and FOUR pass `replace_same_week=True`**, enumerated from the syntax tree of `app.py`, `config.py` and the whole of `worker\`: `_record_email_attachment()` at `app.py:401`, two in `process_once()` at `app.py:2310` and `app.py:2420`, and `_record_kinded_document()` at `worker\attached.py:587`. **The two that do not pass it are `worker\attachments.py:572` and `worker\attachments.py:798`**, the reclassify and change-kind routes, which is the work D28 gives Claude Code. "Both arrival routes" was the word "both" in front of a plural that had never been enumerated, which is the fault CLAUDE.md names |
| The item is published for IntelliBooks Desktop into `Intellibills\Incoming\Attachments\` | Built |
| IntelliBooks Desktop picks those items up | ~~**Not built**~~ **Built, not proved. Corrected 2026-11-30 by the consultant session, which wrote the row wrong in the first place.** `drainAttachments()` is at line 2011 of `IntelliBooks-Desktop-v3.html`, wired to the **Check Documents** button on the Documents tab at line 325, and it writes `...\Intellibills\Attachments\{client_id}-attachments.json`. It has never been run for real. The row was written from the state before that afternoon's build and contradicted section 4 of `2026-11-30_HANDOVER_attach_pointer_and_documents_tab.md` |
| The Uber week is imported and its statement attached | Built |
| Post writes the client folder copy | Built |

**The one gap, and it does not stop the batch.** The Documents tab reads
`Intellibills\Attachments\{client_id}-attachments.json`, written by the drain of
`Intellibills\Incoming\Attachments\`, which is the part of step 10br still
outstanding. **Checked on Paul's machine on 2026-11-30: there is no
`Intellibills\Attachments\` folder at all, and `Incoming\Attachments\` holds one
published item, `8a517f4f-2581-4baf-a435-af81a2c844fc.json`, the Client_004
statement of September, which nothing has ever collected.** So the Documents tab
is empty for every client. Attaching a week's statement does not depend on it,
because `uberAttachStatement()` reads the PDF from the Uber parser's own
`pdfs_by_hash` folder.

**The backfill's dry run was run on 2026-11-30 at 16:18 GMT and is clean.** Paul ran
`.\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py` from
`C:\LastingImpact\receipt_capture`. 14 files in App Statements folders, 14 statements rows
to write, 0 already a statements row, 0 refusals. All 14 are Client_007, platform uber,
`source=desktop`, weeks ending 2026-07-06 to 2026-10-05, and each row's `statement_id` is the
id of the `bank_attachment` receipt it was matched to. Every row also moves that receipt to
`reclassified`, which is D21b. Checked by the consultant session against two other records:
the 14 week endings equal the `period_end` values in the parser's
`uber_statements_summary_YE2027.csv`, and equal the 14 `Uber_{week}.pdf` files in
`...\Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\`, with nothing left
over either way. **`--write` was held on Paul's decision of 2026-11-30**, to keep the order
below rather than because the dry run showed anything.

**The order before the batch.** Claude Code's work from
`PROMPT_claude_code_2026-11-30_attach_pointer_and_replace.md`, then the backfill's
`--write` with the pipeline stopped. D27 is why `--write` comes first: until it
runs, Shaun Brzyski's fourteen statements are `bank_attachment` receipts, and
attaching one of those in IntelliBooks Desktop fails in two folders.

## D31. The two sides decide "pointed" differently, and it is left as it is

**Decision, Paul, 2026-11-30: leave it.** Item 3 of Claude Code's report
`2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`.

**What disagrees.** `attachedDocumentHolder()` at line 8480 of
`IntelliBooks-Desktop-v3.html` marks a line pointed when another transaction in the
books carries the same `docHash`. `record_attached_document()` in `worker\attached.py`
points when `find_blocker_by_hash()` says the client already has those bytes as a
`bank_attachment` receipt.

**The case that falls between them.** `docHash` was added on 2026-11-30 for D25, so a
document attached before that carries none. Attach the same bytes to a second line and
Desktop finds no holder and marks the line not pointed, while Intellibills finds the
first receipt and points. Detach on that line then sends a `discarded` note, which by
D25 is not followed through a pointer, so it lands in `Resolutions\failed\`.

**Why leaving it is reasonable.** Nothing is lost and nothing is duplicated: the note
fails loudly and the first line keeps its document and its copy. It needs a document
from before 2026-11-30, re-attached to a second line, and then detached. **And it
shrinks**: the backfill's `--write` turns Shaun Brzyski's statement receipts to
`reclassified`, which `find_blocker_by_hash()` does not count, so for those fourteen the
two sides agree again.

**Not done, and recorded so it is not re-proposed as new.** Backfilling `docHash` for
documents attached before 2026-11-30, and giving the failed note a reason that names the
refusal rather than "No receipt matches this note". Both were offered and neither was taken.

## D32. Bytes already an `ok` receipt, attached with no kind, are filed again

**Decision, Paul, 2026-11-30: leave it.** Flag F1 of
`2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`.

**What happens today, and it is unchanged.** D25's pointer is followed only where the
client already holds those bytes as a `bank_attachment` receipt. Bytes that are an `ok`
receipt, one emailed in and published, get a second `bank_attachment` row on the attach
route with no kind, and at Post a second client folder copy. The same is true of bytes
already an App Statement or Attachment on that route.

**Why it is left.** Pointing a document id at an `ok` receipt would make Attach Doc
behave like Attach on the Receipts tab, which is a change to how the two routes differ
rather than a repair. That is the same reasoning as D27. Claude Code's recommendation
was to leave it until a real case appears, and that is the decision.

**What would show it.** A second copy of one document in the client folder, where the
first arrived by email and the second was attached to a bank line by hand.

## D33. A published item from before the migration keeps its old `client_copy` path

**Decision, Paul, 2026-11-30: leave it.** Found when the Documents tab drain was run for
real for the first time, on Client_004.

**What it is.** The item published in September for Client_004's Uber statement of week
ending 2026-04-12 carries
`client_copy` = `Statements\2026-27\uber\uber_2026-04-12.pdf`. That is the shape before
D5 and the migration of 2026-11-29: `Statements\` rather than
`Source Docs\{tax year}\Platform statements\{Platform}\`, and lowercase `uber` in the
folder and the filename where D13 and D14 give `Uber\Uber_2026-04-12.pdf`. Nothing
rewrites a published item that has already landed, so the Filed column on the Documents
tab names a folder that no longer exists.

**Why it is left.** It is one row of test-client data and the path is only displayed. The
item is republished whenever the document is replaced or its kind changes, and that
republish carries the current path, so a live document corrects itself the first time
anything happens to it.

**What would change the answer.** A real client's row showing a dead folder, which would
mean a document that has not been touched since the migration and is being looked for.

## D34. The Uber parser stops writing into the client folder

**Decision, Paul, 2026-11-30: the parser stops, Intellibills keeps writing.** This
closes the one unsettled row of the one-writer table under D5, which had read "not
settled, see the open item below" since 2026-11-29.

**What was wrong.** Two systems copied the same Uber statement PDF into the client
folder and neither knew about the other. `get_statements_dir()` in
`C:\LastingImpact\uber-phase1-ingestion-worker\worker\config.py`, read 2026-11-30,
returned `<clients_root>\<client_folder>\Statements\<tax year>\uber` and the
function creates the folders below the client folder. The migration of 2026-11-29
removed that shape, so the next parser run would have recreated it and put a second
copy of every week in it.

**Why Intellibills is the writer that stays**, in the order the reasons were put to
Paul:

- Intellibills takes the path from a firm setting, `client_folders.app_statements` in
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json`,
  read 2026-11-30, which is `Source Docs\{tax_year}\Platform statements\{platform}`
  below `client_top_folder`. The parser's path was a constant and would need editing
  every time the structure moved. D6.
- Intellibills writes at Post, because the firm's `client_copy_trigger` is `post`, so
  the copy appears when the transaction is signed off.
- Nothing reads the parser's client folder copy. `uberAttachStatement()` takes the PDF
  from the parser's `pdfs_by_hash\` folder and `viewAttachedDocument()` looks in
  `Intellibills\Attached\` and `Attached\processed\`.
- The parser keeps its immutable `pdfs_by_hash\` copy either way, so no evidence is
  lost.

**What was changed.** `clients_root` removed from `FIRM_REGISTRY["intellitax"]` in the
parser's `worker\config.py`, so `get_statements_dir()` returns `None` for that firm.
The superseded line is kept as a comment beside it. Made by the Cowork consultant
session at Paul's instruction, 2026-11-30 21:36 GMT, which is a departure from that
repository's pattern of writing a prompt for Claude Code. `python -m py_compile`
passed; `FIRM_REGISTRY` read back from the parsed syntax tree leaves `intellitax` with
`active` and `out_root` only; the file was staged back off Paul's machine and the md5
matched, `b3c87b47b16260bfa0732a47caccc077`.

**Not done, and it is Claude Code's in the parser's own project.** The change is not
committed. `demofirm` never had a `clients_root`, so nothing else moves. Whether
`get_statements_dir()` and the runner's `statement_copy` fields should be removed
rather than left returning `None` is not decided and was not raised.
