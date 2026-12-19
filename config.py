import json
import logging
import os
import pathlib
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent

# Two roots, and they must not share a parent. Design document 18.2a, amendments
# 76 and 79.
#
# The practice root is in OneDrive and holds what is safe to sync: documents that
# are written once and never held open, closed backups, exports and the two
# registries. The local root is outside any synced folder and holds what is not
# safe to sync: the live WAL database, which the pipeline holds open and writes on
# every poll, and the process logs, which are appended to on every poll and whose
# OneDrive conflict copies would be worse than useless.
#
# There is deliberately no constant above these two. DATA_DIR used to parent both
# the document store and the database, which is how the database came to be one
# rename away from sitting in OneDrive. Amendment 76 removed it rather than
# repointing it, for that reason. Do not reintroduce a shared parent.
# Sub-step 10d.21, done 2026-09-03. These were ONEDRIVE_ROOT and LOCAL_ROOT, and
# the environment variables were ONEDRIVE_ROOT and INTELLIBILLS_LOCAL_ROOT. Each
# old name stated a thing that is not the property that matters: nothing in this
# pipeline calls a Microsoft API, and what matters about the first is that it is
# the practice root and about the second that it is not synced. ~~Neither
# variable is set in .env or .env.example, so the rename changes no
# configuration.~~ **Corrected 2026-09-06: both are set in both files now, and
# both are required.** The defaults that used to sit here were one person's own
# folders; _required_root below explains what they did on any other machine.


def _required_root(variable: str) -> Path:
    """One root, read from the environment with no default and no fallback.

    Called once per root, so each root gets its own check and its own message. A
    combined message makes a person check the variable that was already right.

    **The check is the definition, so it cannot run after the folders are made.**
    The mkdir block below builds the folders this module's constants name, from
    these two roots, at import, and until 2026-09-06 this module carried one
    machine's own folders as the defaults, so a bare `import config` anywhere
    else built that person's folder tree on that disk. It happened twice, on
    29 July and on 2026-09-03, both times from the Linux sandbox, and it is the
    fourth trap in CLAUDE.md.

    ~~builds five directories from these two roots~~ **Corrected 2026-09-16.**
    The count was right when written and wrong by the time anybody read it: the
    block held five until 2026-09-09, six until 2026-09-14 and seven after,
    counted from this file's own syntax tree across the commits that touched it.
    **A sentence about a set states what the set is for rather than how many
    members it has**, which is the same rule `tests/test_client_top_folder.py`'s
    `MkdirMembershipTest` applies to the block itself: that test names them, and
    it is the place to look for the list.

    Which is why absoluteness is the test and not a nicety. A Windows path string
    has no leading separator on Linux, so Path(...).is_absolute() is False there:
    the check makes the sandbox raise instead of making folders.
    """
    value = os.environ.get(variable)
    if not value or not Path(value).is_absolute():
        raise RuntimeError(
            f"{variable} is required and must be an absolute path. It read "
            f"{value!r}. There is no default: config.py carried one until "
            f"2026-09-06 and it was one person's own folder, which is how a "
            f"bare import made folders on machines it did not belong to. Set "
            f"it in {BASE_DIR / '.env'}, unquoted and with the backslashes "
            f"unescaped, and see {BASE_DIR / '.env.example'} for the shape."
        )
    return Path(value)


def _required(variable: str, what: str) -> str:
    """One setting, read from the environment with no default and no fallback.

    Presence is the whole test, which is why this is not _required_root. That
    one demands an absolute path because a relative one silently makes folders
    in the wrong place; there is no equivalent shape to check in a hostname, a
    mailbox or a password.

    `what` says what the setting is and is printed in the message, so a person
    who has never seen this file learns what to put there. One call per
    variable and one message per variable, for the reason _required_root's
    docstring gives: a combined message makes a person check the variable that
    was already right.

    **The sentence saying why there is no default is true of all eight settings
    that reach this helper, and it was not until 2026-09-07.** It read
    "config.py carried one firm's own values here until 2026-09-07, so another
    installation inherited them instead of being asked for its own", which is
    the history of the four SMTP settings amendment 253 changed. The four item
    173 changed were bare os.environ[...] subscripts, so config.py never held a
    value for any of them and none was ever inherited. **One helper cannot tell
    two histories, and item 173's whole subject is the message**, so the
    sentence now states the rule rather than the incident. Paul's instruction,
    2026-09-07, and the SMTP four's messages changing with it is the point.

    _required_root's message keeps its own account, which says the same thing
    and is true there: the roots really did carry one person's own folders
    until 2026-09-06. It is deliberately not shared with this one.
    """
    value = os.environ.get(variable)
    if not value:
        raise RuntimeError(
            f"{variable} is required. It read {value!r}. {what} There is no "
            f"default, because this is one installation's own value and "
            f"config.py must not answer for it. Set it in "
            f"{BASE_DIR / '.env'}, unquoted, and see "
            f"{BASE_DIR / '.env.example'} for the shape."
        )
    return value


def _required_int(variable: str, what: str) -> int:
    """The same, for a setting that has to be a whole number.

    int() on its own raises ValueError naming the string and not the variable,
    so a mistyped port would report `invalid literal for int() with base 10:
    '46 5'` and leave a person guessing which setting it came from.
    """
    value = _required(variable, what)
    try:
        return int(value)
    except ValueError:
        raise RuntimeError(
            f"{variable} must be a whole number and it read {value!r}. "
            f"{what} Set it in {BASE_DIR / '.env'}."
        ) from None


PRACTICE_ROOT = _required_root("INTELLIBILLS_PRACTICE_ROOT")
UNSYNCED_ROOT = _required_root("INTELLIBILLS_UNSYNCED_ROOT")

# One folder per owner in the practice root, so nothing of ours sits in
# IntelliBooks' folder any more. Amendment 72.
INTELLIBILLS_ROOT = PRACTICE_ROOT / "Intellibills"

# CLIENTS_ROOT was `PRACTICE_ROOT / "Clients"` on this line until 2026-09-07. It
# is assigned further down now, beside the registry loader it needs: see
# _client_top_folder(). Sub-step 10e.14, piece three, and amendment 261.
#
# It is not composed here any more because the client top folder is the firm's
# own filing structure, per design document 18.2, and not storage this product
# owns. While the literal was on this line, a firm whose top folder is called
# anything but `Clients` needed a code change, and the folder was forced to sit
# under the practice root when it need not sit there at all.

# ~~CLIENT_INTELLIBOOKS_FOLDER_NAME = "IntelliBooks"~~,
# ~~CLIENT_RECEIPTS_FOLDER_NAME = "Receipts"~~,
# ~~CLIENT_APP_STATEMENTS_FOLDER_NAME = "App Statements"~~,
# ~~CLIENT_STATEMENTS_FOLDER_NAME_BEFORE_10BR = "Statements"~~,
# ~~CLIENT_BANK_STATEMENTS_FOLDER_NAME = "Bank Statements"~~ and
# ~~CLIENT_OTHER_ATTACHMENTS_FOLDER_NAME = "Other Attachments"~~ **were here and
# are DELETED, 2026-11-29**, decisions D5 and D6 of
# `2026-11-29_NOTE_client_folder_structure.md`.
#
# D5 removes the client `IntelliBooks\` parent: it was named after IntelliBooks
# and held `Receipts\`, which Intellibills writes. D6 moves every folder inside a
# client folder into the firm setting `client_folders` in firms.json, read by
# `_client_folders()` below, because IntelliBooks-Desktop-v3.html holds the same
# names as bare literals and a constant here could not stop the two drifting.
#
# **Deleted rather than left unused.** A folder-name constant nothing reads is one
# import away from being a second source of the name again, which is the drift D6
# exists to end. The old values survive in exactly one place,
# `migrate_2026_11_29_client_folders.py`, which has to know where things were.

# The per-client delivery log, one file per client inside IntelliBooks' own
# folder: IntelliBooks\Delivery\{client_id}.log. Step 10az, amendment 456.
# One line per document this pipeline actually copies into that client's folder,
# so step 10au can compare what is in the folder against what was recorded as
# delivered there. Written by worker/client_copy.py and by nothing else.
#
# **Strings rather than a Path constant, and the reason is not brevity.** A
# `DELIVERY_LOG_DIR = INTELLIBOOKS_ROOT / "Delivery"` would be a twenty-second
# Path constant resolved at import, so it would need adding by hand to
# tests/resolution_fixtures.py's TempEnvironment, to test_path_layout.py's
# ALLOWED set and to test_conftest_redirect.py's count, and a test that forgot
# the first of those would append to the LIVE IntelliBooks\Delivery\ on every
# run. Composed at call time from INTELLIBOOKS_ROOT instead, it inherits that
# constant's redirect everywhere it is already pinned, with no new list entry
# for anyone to remember. This is CLIENT_RECEIPTS_FOLDER_NAME's own reasoning
# one step further on.
DELIVERY_FOLDER_NAME = "Delivery"
# `.log` rather than `.ndjson`, which is what LOGS_DIR's event logs use.
# Amendment 456 names the file IntelliBooks\Delivery\{CODE}.log and Desktop will
# read that name. The CONTENT is NDJSON either way, one JSON object per line, so
# the extension differs from the convention and the format does not.
DELIVERY_LOG_SUFFIX = ".log"

# In OneDrive, under the practice root.
FILES_DIR = INTELLIBILLS_ROOT / "Documents"
BACKUPS_ROOT = INTELLIBILLS_ROOT / "Backups"
RECEIPT_INBOX_ROOT = INTELLIBILLS_ROOT / "Receipt Inbox"
# Review leaves the client folder and is keyed on client_id, not the name. 10d.54.
# A receipt awaiting a human is work in progress, not a client-facing document.
REVIEW_ROOT = INTELLIBILLS_ROOT / "Review"
# Where an export is written. Step 10r, amendment 359, Paul's decision of
# 2026-09-12 closing outstanding item 37. `export_bookkeeping.py` and
# `capture_report.py` both had `OUTPUT_DIR = config.BASE_DIR / "exports"`, so
# the repository held an `exports\` while the practice root already held
# `Intellibills\Exports\` with two CSVs of 2026-08-18 in it. Two folders for one
# thing, which is the same fault the logs half of item 37 existed to remove.
#
# **Why the practice root rather than the repository.** CORRECTED 2026-09-15 by
# amendment 475, on Paul's finding. This said "18.2's third rule is that each
# store has one owner". That is not what 18.2c's third rule says; that rule is
# about the two stores never holding the same set. One owner per store is 18.2's
# TABLE, not a numbered rule. 18.2's table gives each store one owner, and an
# export is an Intellibills output for a
# person rather than source. The repository anchor was convenience: `BASE_DIR`
# was the nearest stable path when those scripts were written.
#
# **Why sync is not an objection.** 18.2a's test is whether a file is held open
# while it is written. An export is written once and closed, like the document
# store and `backup_db()`'s output, both of which are already in OneDrive while
# the live database is not.
#
# **What the change did not lose.** Both scripts still pin `OUTPUT_DIR` to a
# constant rather than writing a relative path, and each still says why in its
# own comment. That reason is about having an anchor, not about which anchor.
EXPORTS_DIR = INTELLIBILLS_ROOT / "Exports"
CLIENTS_JSON = INTELLIBILLS_ROOT / "clients.json"
FIRMS_JSON = INTELLIBILLS_ROOT / "firms.json"
PIPELINE_STATUS_PATH = INTELLIBILLS_ROOT / "pipeline-status.json"

# The chart bundle IntelliCharts publishes for this product. Read only, and never
# created here: `publish_master.py` in IntelliCharts\ writes it, so a missing
# folder is a fault to report rather than one to paper over with a mkdir.
# This is Intellibills' own copy. IntelliBooks\Charts\ holds the same content and
# belongs to the other product; ~~nothing here may read it. The flow is one way.~~
# **Qualified 2026-11-20 by F21**: nothing here reads it unless the firm has
# turned `ledger_check` on, and then only the ledger check reads it, because
# the job there is to check what IntelliBooks shows. Amendment 628. Everything
# else in the pipeline reads this copy.
CHARTS_DIR = INTELLIBILLS_ROOT / "Charts"
# The chart every client falls back to while `chart_code` is absent from the
# registry, and the one an unrecognised `chart_code` falls back to as well. Named
# here because it is the only filename in the bundle that is not
# "{chart_code}.csv": chart_library.csv calls the master chart MASTER.
MASTER_CHART_FILENAME = "Master_COA.csv"

# Local, outside any synced folder.
DB_PATH = UNSYNCED_ROOT / "db" / "receipts.db"
LOGS_DIR = UNSYNCED_ROOT / "logs"
RUNS_LOG = LOGS_DIR / "runs.ndjson"

# Process state, not a document, so it belongs on this side of 18.2a for the
# same reason the live database and the process logs do. Paul's decision,
# 2026-09-07. It was INTELLIBILLS_ROOT / "pipeline.lock" until then, inside
# OneDrive, where its Windows attributes read Archive, ReparsePoint: a Files
# On-Demand placeholder, so every read of it went through the sync filter. It is
# written and deleted on every start and stop, which is churn a synced folder
# does not want, and acquire_lock() in app.py sets existing_pid = None inside a
# bare except and treats None as stale, so a read that fails for any reason
# reads as "no live pipeline". run.log recorded 16 starts on 2026-09-06 and 16
# "Stale pipeline lock detected, removing", with no refusals at all. Whether the
# sync filter caused that is not knowable now; this removes it from the
# question. No mkdir is needed here: acquire_lock() calls
# lock_path.parent.mkdir(parents=True, exist_ok=True) before it touches the
# file, and UNSYNCED_ROOT / "db" is already created below in any case.
PIPELINE_LOCKFILE = UNSYNCED_ROOT / "pipeline.lock"

# Where IntelliBooks Desktop writes its resolution notes, per design document 12.2.
# Deliberately not created at import, unlike the directories below: the pipeline
# creates it on demand, and importing config should not make a folder in OneDrive
# on a machine that has never run the back-feed.
#
# **No environment override, deliberately.** There was one until 2026-09-13,
# read from `RESOLUTIONS_DIR` in `.env` and falling back to this same default.
# `IntelliBooks-Desktop-v3.html` hardcodes this folder and cannot read the
# pipeline's `.env` at all, so a value set on this side would have parted the
# two halves silently. Removed by sub-step 10ag, closing outstanding item 70,
# amendment 386: one fixed location that both products necessarily agree on.
RESOLUTIONS_DIR = INTELLIBILLS_ROOT / "Resolutions"

# Where IntelliBooks Desktop hands over a document attached to a bank
# transaction, per sub-step 10f.38. One folder, with `processed\` and `failed\`
# inside it, exactly as RESOLUTIONS_DIR above: same never-delete rule, same
# `.error.txt` beside a failure, and the pipeline drains it on every poll.
#
# **Desktop cannot write into `Intellibills\Documents\`**, which is the archive
# of record and has one writer per 18.2, so it needs somewhere to put the file
# and a message naming it. This is that somewhere.
#
# **`Attached`, not `Attachments`.** 18.2a plans `IntelliBooks\Attachments\`
# for the evidence attached to a transaction on the other product's side, and
# two folders one word apart in two product trees is the trap `CLAUDE.md`
# records about `postTxn()` and `postReceiptToCashbook()`.
#
# Deliberately not created at import, for RESOLUTIONS_DIR's reason: importing
# config should not make a folder in OneDrive on a machine that has never
# attached a document. `_consume_attached_documents()` in `app.py` creates it.
ATTACHED_DIR = INTELLIBILLS_ROOT / "Attached"

# Each client's taught supplier mappings, published for IntelliBooks Desktop.
# Sub-step 10bs.10, pipeline half, amendment 554, Paul's decision of
# 2026-11-13, option A. One file per registered client,
# `{client_id}{SUPPLIER_MAPPINGS_SUFFIX}`, written by `worker/supplier_mappings.py`
# and by nothing else. Desktop reaches it through its practice-root grant as
# `Intellibills\Supplier Mappings\`.
#
# **Its own folder, not `Intellibills\Receipts\`.** That folder is the receipt
# record store, which section 20.1 defines and which the Receipts tab alone
# writes. Every exchange folder here has one writer, and this one is the
# pipeline's.
#
# **A Path constant, for ATTACHED_DIR's reason**: it is redirected per test in
# `tests/resolution_fixtures.py`, so a test's file cannot be read by the next.
# Not created at import; the writer makes it on demand.
SUPPLIER_MAPPINGS_DIR = INTELLIBILLS_ROOT / "Supplier Mappings"
SUPPLIER_MAPPINGS_SUFFIX = "-mappings.json"
# **Every key in the file is named here, and the Desktop reader is written
# against these names.** The CLIENT_TOP_FOLDER_FIELD precedent: two products
# built by sessions that cannot see each other agree on a name or silently stop
# meeting. `tests/test_supplier_mappings.py` pins every value.
SUPPLIER_MAPPINGS_SCHEMA = 1
MAPPINGS_SCHEMA_FIELD = "schema"
MAPPINGS_CLIENT_ID_FIELD = "client_id"
# A list, and an EMPTY list for a registered client with no mappings, so the
# reader can tell "nothing taught" from "no file published".
MAPPINGS_LIST_FIELD = "mappings"
# One object per row of `categorisations_client_vendors`, as stored: no
# trimming, no case folding, no merging. Comparison is the reader's.
MAPPING_VENDOR_KEY_FIELD = "vendor_key"
MAPPING_VENDOR_NAME_FIELD = "vendor_name"
MAPPING_NOMINAL_CODE_FIELD = "nominal_code"
MAPPING_ACCOUNT_NAME_FIELD = "account_name"
MAPPING_TIMES_SEEN_FIELD = "times_seen"
MAPPING_LAST_UPDATED_FIELD = "last_updated"
# The row's own id, added 2026-11-14 by flag F2 of step 10bu so IntelliBooks
# Desktop can name one row to change or delete. The natural key, client, key
# and name, would also do today, but `vendor_name` is nullable and SQLite's
# UNIQUE lets NULLs repeat, so only the id names exactly one row in every case.
MAPPING_ID_FIELD = "mapping_id"
# What the shared firm pool answers for this mapping's supplier name, where it
# answers with a DIFFERENT code, and null otherwise. Flag H2, Paul's decision
# of 2026-11-14: tell the operator on screen. Read through
# `Repository.get_firm_vendor()`, the reader layer 2 uses, so it is what another
# client receiving this supplier name is actually given. **This is the only
# part of the firm pool that is published**, Paul's decision of 2026-11-13 that
# the pool itself is not, and it is published only beside a client mapping.
MAPPING_FIRM_POOL_CODE_FIELD = "firm_pool_code"
MAPPING_FIRM_POOL_ACCOUNT_NAME_FIELD = "firm_pool_account_name"

# The two resolution note words that change a taught mapping. Flag F2, Paul's
# decision of 2026-11-14, option 1: the nominal code can be changed and the row
# can be deleted; the supplier name and the vendor key cannot be changed, because
# they are the row's identity. Through RESOLUTIONS_DIR, as RULE_SAVED_ACTION is,
# and with no receipt_id. `worker/mapping_notes.py` holds the shapes.
MAPPING_CODE_CHANGED_ACTION = "mapping_code_changed"
MAPPING_DELETED_ACTION = "mapping_deleted"

# The audit trail for rule and mapping writes, table `rule_mapping_events`.
# Flag F8, Paul's decisions of 2026-11-14: "Well we need one", and "Both", for
# rules and taught mappings alike. Stored values, read by nobody outside this
# product today.
AUDIT_SUBJECT_RULE = "rule"
AUDIT_SUBJECT_MAPPING = "mapping"
AUDIT_ACT_SAVED = "saved"          # a new row
AUDIT_ACT_CHANGED = "changed"      # an existing row written again
AUDIT_ACT_DELETED = "deleted"
AUDIT_OUTCOME_APPLIED = "applied"
AUDIT_OUTCOME_NO_CHANGE = "no_change"  # applied, and there was nothing to do
AUDIT_OUTCOME_REFUSED = "refused"
# Where a write came from. Teaching writes record their own, see the callers.
AUDIT_SOURCE_DESKTOP_NOTE = "desktop_note"

# The sector a client carries until somebody sets one. Outstanding item 29: no
# control sets a sector, so every client carries this today. Named here for
# step 10bu, whose sector rules must never key on it. **Seven other literals of
# the same string sit in production code and were not changed by 10bu**; they
# are flagged in its report rather than swept here.
UNSPECIFIED_SECTOR = "UNSPECIFIED"
# The client record's key for it, item 40, and the key IntelliBooks Desktop
# wrote before item 40. The second is read by `load_clients()` and nowhere else.
SECTOR_FIELD = "sector"
LEGACY_SECTOR_FIELD = "trade"

# Receipt rules, layer 0. Step 10bu, amendments 559 and 565.
#
# **A rule carries a scope.** `client` answers for one client, `firm` for every
# client of one firm, `sector` for every client of one sector. `scope_id` holds
# the client_id, the firm_id or the sector accordingly. A sector rule is stored
# and matched by the same path and can never match while every client is
# UNSPECIFIED_SECTOR, which is decision 2: it starts working the day a client
# can be given a sector, with no further change here.
RULE_SCOPE_CLIENT = "client"
RULE_SCOPE_FIRM = "firm"
RULE_SCOPE_SECTOR = "sector"
# **Narrowest first, and the order is load-bearing**: `get_client_rules()`
# ranks scopes in this order at equal priority, Paul's decision on flag F1,
# amendment 568. `tests/test_receipt_rules.py` pins it.
RULE_SCOPES = (RULE_SCOPE_CLIENT, RULE_SCOPE_FIRM, RULE_SCOPE_SECTOR)
# The four condition types, unchanged by 10bu.
RULE_CONDITION_TYPES = ("contains", "exact_match", "startswith", "regex")
# **What a rule may match on, and nothing else.** Paul's decision 5 of
# 2026-11-14: the supplier name and the vendor key.
# ~~`detail` is the stored word for the supplier name~~: renamed to
# `supplier_name` on 2026-11-14, Paul's decision on flag F3, while the rules
# table was empty and nothing had written a rule. `detail` also names a column
# on categorisations_client_vendors meaning something else.
RULE_FIELD_SUPPLIER_NAME = "supplier_name"
RULE_FIELD_VENDOR_KEY = "vendor_key"
RULE_CONDITION_FIELDS = (RULE_FIELD_SUPPLIER_NAME, RULE_FIELD_VENDOR_KEY)

# The two resolution note actions that write rules. They travel through
# RESOLUTIONS_DIR beside the receipt notes, which is the route corrections
# already take, and carry no receipt_id because a rule is not about a receipt.
RULE_SAVED_ACTION = "rule_saved"
RULE_DELETED_ACTION = "rule_deleted"
# In a note, `rule_id` is top level on both actions and `rule` is the object a
# `rule_saved` note carries, keyed on the RULE_*_FIELD names below.
RULE_NOTE_RULE_FIELD = "rule"

# Each client's receipt rules, published for IntelliBooks Desktop. One file
# per registered client, `{client_id}{RECEIPT_RULES_SUFFIX}`, written by
# `worker/receipt_rules.py` and by nothing else. **Its own folder**, for
# SUPPLIER_MAPPINGS_DIR's reason: every exchange folder has one writer. A
# client's file lists every rule that answers for that client, whatever its
# scope, in the order layer 0 tries them, so a firm rule appears in the file of
# every client of that firm. Not created at import.
RECEIPT_RULES_DIR = INTELLIBILLS_ROOT / "Receipt Rules"
RECEIPT_RULES_SUFFIX = "-rules.json"
RECEIPT_RULES_SCHEMA = 1
RULES_SCHEMA_FIELD = "schema"
RULES_CLIENT_ID_FIELD = "client_id"
# A list, empty for a registered client with no rules.
RULES_LIST_FIELD = "rules"
# One object per rule. The same names are the keys of a note's `rule` object.
RULE_ID_FIELD = "rule_id"
RULE_SCOPE_FIELD = "scope"
RULE_SCOPE_ID_FIELD = "scope_id"
RULE_NAME_FIELD = "rule_name"
RULE_PRIORITY_FIELD = "priority"
RULE_VENDOR_KEY_FIELD = "vendor_key"
RULE_CONDITION_TYPE_FIELD = "condition_type"
RULE_CONDITION_FIELD_FIELD = "condition_field"
RULE_CONDITION_VALUE_FIELD = "condition_value"
RULE_NOMINAL_CODE_FIELD = "nominal_code"
RULE_ACCOUNT_NAME_FIELD = "account_name"
RULE_CREATED_AT_FIELD = "created_at"
RULE_UPDATED_AT_FIELD = "updated_at"

# Three of these four are REQUIRED and none of the three has a default. Item 173
# of 2026-08-20_LIST_outstanding_items_and_decisions.md, Paul's decision,
# 2026-09-07. They were bare os.environ[...] subscripts, which is not the defect
# the SMTP four had: a subscript carries no value, so nothing here was answering
# for an installation that had not been asked. What it did was refuse with
# `KeyError: 'IMAP_HOST'`, which names no file, explains nothing, and is the
# first thing somebody sees on a fresh checkout. The whole of this change is the
# message.
#
# IMAP_PORT is deliberately left alone and keeps its default. 993 is the
# standard IMAPS port rather than one firm's value, which is the distinction
# amendment 253 rested on when it made SMTP_PORT required. Held by
# tests/test_required_imap_and_openai.py's
# test_the_port_is_deliberately_left_with_its_default, so the inconsistency is a
# recorded exception rather than something a reader has to notice.
IMAP_HOST = _required(
    "IMAP_HOST", "It is the mail server the capture mailbox is read from.")
IMAP_PORT = int(os.environ.get("IMAP_PORT", "993"))
IMAP_USERNAME = _required(
    "IMAP_USERNAME",
    "It is the capture mailbox itself, the address clients email their "
    "receipts to.")
IMAP_PASSWORD = _required(
    "IMAP_PASSWORD", "It is that mailbox's password.")

# Required for the same reason and by the same decision. An extraction is billed
# to it, so an installation that has not been asked for one must be told, rather
# than failing at the first receipt with a KeyError naming no file.
OPENAI_API_KEY = _required(
    "OPENAI_API_KEY", "It is the key every extraction is billed to.")
# One model for both OpenAI calls, the receipt reader and layer 5. gpt-4o until
# 2026-12-19: OpenAI retires it from the API on 14 January 2027 and names
# gpt-6-luna as the replacement, amendment 659. **The two calls send their own
# reasoning setting in code**, so this name is the only thing they share, and
# both send `reasoning_effort`, which gpt-4o never took: a model set here must
# accept it.
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-6-luna")

# Which extraction provider the factory builds. Must be a key in
# worker/extraction/factory.py's registry; an unrecognised name fails loudly
# rather than falling back to OpenAI. Switching from the UI is phase 2, see
# design document 10.3.
EXTRACTION_ENGINE = os.environ.get("EXTRACTION_ENGINE", "openai_vision")

# Prefer day-first date interpretation (DD/MM/YY) when ambiguous (both day and month <= 12)
# Can be overridden with environment variable PREFER_DAYFIRST=0
PREFER_DAYFIRST = os.environ.get("PREFER_DAYFIRST", "1") in ("1", "true", "True")

POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "300"))

# All four are REQUIRED and none has a default. Paul's decision, 2026-09-07.
# They carried one firm's own configuration in the source until then:
# mail.lastingimpact.co.uk, port 465 and alerts@lastingimpact.co.uk, none of
# which .env set, so those literals were what actually ran. That is the defect
# the two roots had until 2026-09-06, and it is not cosmetic here either:
# SMTP_USERNAME is the From address and worker/email/alerts.py also prints it
# inside the body of the reply to an unknown sender, so on another firm's
# installation Intellitax's mailbox went into an email to that firm's
# correspondent. SMTP_PASSWORD is included because its default was the empty
# string, which failed at send time rather than at import.
SMTP_HOST = _required(
    "SMTP_HOST", "It is the outgoing mail server alerts are sent through.")
SMTP_PORT = _required_int(
    "SMTP_PORT", "It is the SMTP port, and the code connects with SMTP_SSL.")
SMTP_USERNAME = _required(
    "SMTP_USERNAME",
    "It is the mailbox alerts are sent from. It is the From address the "
    "recipient sees and it is printed in the body of the unknown-sender reply, "
    "so a wrong one publishes somebody else's mailbox to a client.")
SMTP_PASSWORD = _required(
    "SMTP_PASSWORD", "It is that mailbox's password.")

# The five directories this module creates at import used to be made here. They
# are made at the very bottom of the file now, after the last thing that can
# refuse. Paul's instruction, 2026-09-07. Read there for what they are and why
# these five and no others.


# The firm every client in the registry belongs to today, and the single source
# of that value. Amendment 89. Do not restate it as a literal anywhere else:
# app.py had four hardcoded "INTELLITAX" call sites and the intake event log
# split into two files as a result.
#
# Sub-step 10d.19 stops it being a FALLBACK. It is no longer the answer to "what
# firm does this receipt belong to" when nothing could be resolved: the client
# loader refuses a record with no firm, the intake path gives an unresolved item
# no firm at all, and an unattributable event goes to UNATTRIBUTED_FIRM_ID below.
# What it is still legitimately used for is a firm-scoped read where the receipt
# itself is not in hand.
DEFAULT_FIRM_ID = "FIRM001"

# The reserved firm id for an event that cannot be attributed to a firm at all:
# an unsupported attachment, a duplicate skipped before the sender was resolved,
# an unknown sender. Amendment 128, Paul's decision, closing outstanding item 1.
# It produces receipt_events_UNATTRIBUTED.ndjson, which is the point: those
# events used to land in a real firm's log under DEFAULT_FIRM_ID.
UNATTRIBUTED_FIRM_ID = "UNATTRIBUTED"

# The reserved client_id for a receipt whose client could not be resolved.
# Sub-step 10d.16: it is a review item and it reports, and it is never
# status = ok. The value stays; what went is its arrival as a fallback.
UNKNOWN_CLIENT_ID = "UNKNOWN"

# One currency literal, not twelve. Sub-step 10d.31. It was written out six
# times in app.py, four times in worker/resolution/service.py and twice in
# worker/extraction/openai_vision.py, and the extractions column carried it as a
# DEFAULT as well, so a row could acquire a currency nobody wrote.
DEFAULT_CURRENCY = "GBP"

# VAT_RATES and VAT_RATES_IMPLIABLE were here until 2026-09-05. Item 163: the
# ~~rates are published into CHARTS_DIR as vat_rates.csv by publish_master.py~~
# rates were published into CHARTS_DIR as vat_rates.csv until 2026-11-20. From
# that day publish_master.py publishes vat_treatments.csv instead, generated from
# the Rules sheet and from vat_rates.csv, which is now a source file only, in
# C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\. Neither
# bundle holds vat_rates.csv: not Intellibills\Charts\ and not
# IntelliBooks\Charts\, both under
# C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\. Holding a second
# copy here was the two-copies fault the one-bundle arrangement of amendment 194
# exists to prevent.
# worker/vat_rates.py reads the published ~~table~~ treatment list;
# impliable_rates() there is what VAT_RATES_IMPLIABLE was, and it returns the
# same (0.05, 0.2) against the table published on 2026-09-05 and against the
# treatment list published on 2026-11-20.
#
# Kept as a comment rather than deleted silently, for the reason
# worker/database/repository.py:317 was: the deleted dict's keys were design
# document 18.4's old rate vocabulary, `20%`, `5%`, `0% zero-rated`, `Exempt`,
# `Outside scope`, and the master stopped using those words at 08:39 on
# 2026-09-05. A reader who finds them in git history should know they were
# superseded rather than lost.

# A rounding allowance and nothing wider. Sub-step 10d.42 replaces a 0.03
# tolerance, which was three percentage points and would accept 17% or 23% as
# though they were 20%. A receipt rounded to the penny cannot move an implied
# rate by more than a fraction of a point on any receipt worth reading.
VAT_RATE_ROUNDING_ALLOWANCE = 0.002


def _read_registry(path, list_key):
    """Read one registry file. A list, or an object carrying `list_key`.

    IntelliBooks Desktop writes `{version, savedAt, instance, clients: [...]}` and
    reads either shape back, so both are accepted here rather than one of the two
    products dictating the wrapper. A missing file is an empty registry: the
    pipeline is expected to start before 10d.1's file has been placed.

    Raises on unreadable JSON. load_clients() turns that into "keep what is in
    memory", per sub-step 10d.35, and it must not be silently swallowed here.
    """
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        records = payload.get(list_key) or []
        if isinstance(records, list):
            return records
    raise ValueError(f"{path.name} is neither a list nor an object carrying '{list_key}'")


def load_clients():
    """Read clients.json. Returns (by lower-cased email, by client_id).

    Sub-step 10d.1 and section A of the three step 10d briefs. JSON, not CSV, and
    snake_case throughout. Two indexes and no third:

    - CLIENTS_BY_ID is the primary lookup and names one record per client.
    - CLIENTS holds one entry per address in the record's `emails` array, all
      pointing at the same record, because one client may have several addresses.

    CLIENTS_BY_CODE is gone with `client_code`, which no longer exists anywhere.
    Its eleven readers all did `.get(code, {})` with a silent fallback, which is
    how four receipts were filed into the TESTST folder under Clients on 2026-09-01.

    A record with no `firm_id` is refused rather than defaulted, per sub-step
    10d.19: DEFAULT_FIRM_ID stops being a fallback. A record with no `client_id`
    is refused for the same reason. Both are logged and skipped, so one bad
    record does not empty the registry.
    """
    clients_by_email = {}
    clients_by_id = {}
    for record in _read_registry(CLIENTS_JSON, "clients"):
        if not isinstance(record, dict):
            logger.error(f"{CLIENTS_JSON.name}: a client record is not an object; skipping it")
            continue
        client_id = (record.get("client_id") or "").strip()
        if not client_id:
            logger.error(f"{CLIENTS_JSON.name}: a client record has no client_id; skipping it")
            continue
        firm_id = (record.get("firm_id") or "").strip()
        if not firm_id:
            logger.error(
                f"{CLIENTS_JSON.name}: client {client_id} has no firm_id; skipping it. "
                "A client with no firm is refused rather than given the default, "
                "per sub-step 10d.19."
            )
            continue
        client_data = dict(record)
        client_data["client_id"] = client_id
        client_data["firm_id"] = firm_id
        client_data["client_name"] = record.get("client_name", "")
        client_data["client_folder_name"] = record.get("client_folder_name", "")
        # **One word, and it is `sector`.** Item 40, Paul's instruction of
        # 2026-11-17. ~~`trade` is amendment 105's name for what the CSV called
        # business_type. The categorisation engine still calls its own parameter
        # business_type, which is not renamed here: 10d.30 renames the column,
        # not the engine.~~ The engine, both columns and this record all say
        # `sector` now.
        #
        # **The old key is read once, here, and only where `sector` is absent
        # from the record.** IntelliBooks Desktop writes `sector` when it saves
        # a client, so a record nobody has saved since still says the old word.
        # Presence decides, the same as Desktop's reader: a record carrying
        # `sector` empty beside an old value reads as unspecified, which is
        # what Desktop shows for it. **The old key is dropped from the loaded
        # record**, so nothing downstream can read it, and clients.json is
        # never written here.
        legacy = client_data.pop(LEGACY_SECTOR_FIELD, None)
        sector = record[SECTOR_FIELD] if SECTOR_FIELD in record else legacy
        client_data[SECTOR_FIELD] = sector or UNSPECIFIED_SECTOR
        clients_by_id[client_id] = client_data

        emails = record.get("emails") or []
        if not isinstance(emails, list):
            logger.error(f"{CLIENTS_JSON.name}: client {client_id} has a non-list `emails`; ignoring it")
            emails = []
        for address in emails:
            if not isinstance(address, str):
                continue
            address = address.strip().lower()
            if address:
                clients_by_email[address] = client_data

    return clients_by_email, clients_by_id


def load_firms():
    """Read firms.json into firm_id -> firm record. Sub-step 10d.51.

    snake_case throughout, matching clients.json. The `email` field comes across
    from firms.csv unchanged. ~~It deliberately gains no reader: it is
    outstanding item 24 and one of the three fields a firm currently is.~~
    Corrected 2026-10-21: step 10bq gave it its first reader on 2026-10-20,
    closing item 24. `app.py` uses it as the Reply-To address on both automatic
    client emails, in `_mailbox_firm_reply_address()` and at the no-attachment
    alert.
    """
    firms_by_id = {}
    for record in _read_registry(FIRMS_JSON, "firms"):
        if not isinstance(record, dict):
            logger.error(f"{FIRMS_JSON.name}: a firm record is not an object; skipping it")
            continue
        firm_id = (record.get("firm_id") or "").strip()
        if not firm_id:
            logger.error(f"{FIRMS_JSON.name}: a firm record has no firm_id; skipping it")
            continue
        firm = dict(record)
        firm["firm_id"] = firm_id
        firm["name"] = record.get("name", "")
        firms_by_id[firm_id] = firm
    return firms_by_id


# The one key `IntelliBooks-Desktop-v3.html` and this module both have to know.
# Stated once here, so a rename cannot go half done. Amendment 261 fixes it in
# the design document for the reason amendment 241 fixed `practice_root`: the
# two products are built by sessions that cannot see each other, so a field name
# either agrees or the two halves silently stop meeting.
CLIENT_TOP_FOLDER_FIELD = "client_top_folder"


def _client_top_folder(firms: dict) -> Path:
    """The firm's client top folder, off the firm record. Sub-step 10e.14.

    It replaces `PRACTICE_ROOT / "Clients"`, which wrote one firm's folder name
    into the pipeline. The value is the firm's own filing structure, per design
    document 18.2, so this product does not own it, does not create it and does
    not get to name it. It is an absolute path in its own right and need not sit
    under the practice root.

    **There is no default and no fallback to the old composition**, which is the
    rule this project has applied every other time: amendment 245 made both roots
    required and absolute, sub-steps 10d.13, 10d.17 and 10d.19 removed silent
    fallbacks one at a time, and amendment 253 made all four SMTP settings
    required. A default here would also keep the literal `"Clients"` in this
    module, which is the thing sub-step 10e.14 exists to remove. **What it costs
    is stated rather than discovered: a firms.json with no client_top_folder
    will not start the pipeline, and that includes a fresh checkout.**

    **The record is taken because there is exactly one, never because it is
    named.** DEFAULT_FIRM_ID would pick a record here, and sub-step 10d.19 spent
    a step stopping it being a fallback. Local multi-firm is not built and will
    not be built, Paul's decision of 2026-08-20 recorded as amendment 117, so
    more than one firm is refused rather than guessed between.

    Absoluteness is checked for _required_root's reason as well as its own: a
    relative value would file client documents somewhere nobody looks, and a
    Windows path string has no leading separator on Linux, so the fourth trap in
    CLAUDE.md holds for this field exactly as it holds for the two roots.
    """
    where = f"Set it on the Firm Settings page in IntelliBooks Desktop, which writes {FIRMS_JSON}."
    if not firms:
        raise RuntimeError(
            f"{FIRMS_JSON} names no firm, so {CLIENT_TOP_FOLDER_FIELD} cannot "
            f"be read and there is no default for it. The client top folder is "
            f"the firm's own filing structure and this pipeline does not "
            f"compose it: it was PRACTICE_ROOT / 'Clients' until 2026-09-07, "
            f"which wrote one firm's folder name into the code. {where}"
        )
    if len(firms) > 1:
        raise RuntimeError(
            f"{FIRMS_JSON} names {len(firms)} firms, {', '.join(sorted(firms))}, "
            f"and one pipeline serves one firm, so which {CLIENT_TOP_FOLDER_FIELD} "
            f"to use cannot be decided here. Local multi-firm is not built: see "
            f"amendment 117 and section 1 of 2026-09-01_DESIGN_cloud_multi_firm.md. "
            f"Leave one firm in the file."
        )
    firm_id, firm = next(iter(firms.items()))
    value = (firm.get(CLIENT_TOP_FOLDER_FIELD) or "").strip()
    if not value or not Path(value).is_absolute():
        raise RuntimeError(
            f"{CLIENT_TOP_FOLDER_FIELD} on firm {firm_id} in {FIRMS_JSON} is "
            f"required and must be an absolute path. It read {value!r}. There "
            f"is no default: this was PRACTICE_ROOT / 'Clients' until "
            f"2026-09-07, which wrote one firm's folder name into the pipeline "
            f"and forced the folder to sit under the practice root. A relative "
            f"value would file client documents where nobody looks. {where}"
        )
    return Path(value)


# The second key `IntelliBooks-Desktop-v3.html` and this module both have to
# know, held for CLIENT_TOP_FOLDER_FIELD's reason: two products built by
# sessions that cannot see each other either agree on a field name or the two
# halves silently stop meeting. Sub-step 10f.2, amendment 280.
PUBLISH_DESTINATIONS_FIELD = "publish_destinations"

# The third key `IntelliBooks-Desktop-v3.html` and this module both have to
# know, held for CLIENT_TOP_FOLDER_FIELD's reason. Sub-step 10f.12, F16 of
# 2026-08-20_LIST_settings_firm_and_client.md, and amendment 294 fixed both the
# key and its three values so the two halves cannot drift.
CLIENT_COPY_TRIGGER_FIELD = "client_copy_trigger"

# F16's three values, and they are the exact words the Firm Settings page
# writes. **Not the wording used in prose**: amendment 292 says "on successful
# publish" and the record says `publish`, so the words below come from the
# record and from amendment 294, which fixed them for this reason.
CLIENT_COPY_ON_PUBLISH = "publish"
CLIENT_COPY_AT_POST = "post"
CLIENT_COPY_NEVER = "never"
CLIENT_COPY_TRIGGERS = (CLIENT_COPY_ON_PUBLISH, CLIENT_COPY_AT_POST,
                        CLIENT_COPY_NEVER)

# The fourth key `IntelliBooks-Desktop-v3.html` and this module both have to
# know, held for CLIENT_TOP_FOLDER_FIELD's reason. Step 10p part three,
# amendment 340, Paul's decision of 2026-09-12.
#
# **Whether the classifier runs at all, per firm.** It is layer 5 of the
# categorisation engine and it costs money per receipt, so it is off until a
# person turns it on, and the person who turns it on is Paul on the Firm
# Settings page.
#
# **An environment variable was the consultant session's first recommendation
# and was refused.** One cannot be per firm, and the cloud version is one
# service serving several firms, so `.env` would have to be undone the moment
# that lands. Amendment 340.
CLASSIFIER_ENABLED_FIELD = "classifier_enabled"

# F21, Ledger check. Item 69, amendments 627 and 628, Paul's decision of
# 2026-11-20. **The firm granting Intellibills permission to read its books**,
# which point 5 of section 0 of 2026-08-18_BOUNDARY_two_products.md otherwise
# forbids. IntelliBooks Desktop writes it, in the IntelliBooks Settings card;
# nothing here writes it. Absent is off, and off reads nothing under the
# practice root's IntelliBooks folder.
LEDGER_CHECK_FIELD = "ledger_check"

# Where the generated ledgers go, C:\IntelliBooks\ledger on Paul's machine.
# **Read from the environment, and only when the check is on.** A hardcoded
# path would be a Path constant under neither root, which
# tests/test_conftest_redirect.py exists to refuse, and a variable required
# whatever the setting would stop every pipeline that never asked for a ledger.
LEDGER_DIR_VARIABLE = "INTELLIBILLS_LEDGER_DIR"

# IntelliBooks' own folders the check reads, under INTELLIBOOKS_ROOT. Strings
# composed at call time, for DELIVERY_FOLDER_NAME's reason above:
# tests/test_path_layout.py allows no Path constant inside IntelliBooks' folder
# except its root, and a composed name inherits that root's redirect.
LEDGER_BOOKS_FOLDER_NAME = "Books"
LEDGER_CHARTS_FOLDER_NAME = "Charts"

# The result IntelliBooks reads, one entry per client, in Intellibills' own
# folder beside pipeline-status.json. Composed at call time for the same reason.
LEDGER_CHECK_FILENAME = "ledger-check.json"

# The one destination there is. The setting is an object keyed by destination
# rather than a bare string, so a second consumer can be added later without
# moving the first. Amendment 280 fixes the spelling of the key.
INTELLIBOOKS_DESTINATION = "intellibooks"

# The marker on a `receipts` row whose document was attached to a bank
# transaction in IntelliBooks Desktop rather than sent to the pipeline. Sub-step
# 10f.38, Paul's decision of 2026-09-11, amendment 320.
#
# **An eighth `receipts.status` value, and the only new vocabulary this
# sub-step adds.** It is not `ok` and not `failed`: it says the one true thing
# about the document, which is that it was recorded and never offered to
# extraction. The seven that existed are all validation or processing outcomes,
# so every one of them would have claimed a validation that never ran.
#
# **Here rather than in `worker\attached.py`, because three modules read it**
# and one definition is what stops them drifting. `NOTE_APPLIED_OUTCOMES` is
# the precedent: `app.py` and `worker\resolution\service.py` each carried their
# own tuple of the applied outcomes, a third word was added to one of them, and
# every successfully applied Post-time message went to `failed\` on the first
# run. This module is already where the shared vocabulary lives, next to
# `UNKNOWN_CLIENT_ID`, `DEFAULT_FIRM_ID` and the three trigger values above,
# and putting it in `worker\attached.py` would make `worker\client_copy.py`
# import the intake module to read one string.
#
# **What reads it.** `worker\attached.py` writes it; `worker\client_copy.py`
# lets it past the `ok`-only gate, because the folder shows the result of the
# work and a document attached to a posted transaction is a result;
# `worker\resolution\service.py` takes the copy's name from the transaction
# rather than from an extraction row that does not exist.
BANK_ATTACHMENT_STATUS = "bank_attachment"

# The receipt statuses whose byte-identical resend is refused by the file-hash
# duplicate block, `Repository.find_blocker_by_hash()`. Item 34, amendment 571, and
# Paul's decision of 2026-11-14 that adds the second. **The test is whether
# there is anything to retry.** `ok` worked; a `bank_attachment` is filed
# against a posted transaction. Both are finished work, so a second copy is a
# duplicate. `failed`, `needs_review`, `retry_exhausted` and
# `possible_duplicate` mean the operator is giving it another go, and
# `discarded` stopped blocking a resend on his decision of 2026-09-10.
HASH_DUPLICATE_STATUSES = ("ok", BANK_ATTACHMENT_STATUS)

# ---------------------------------------------------------------------------
# Step 10br: Attachments, stage one. Paul's decisions of 2026-10-21, 2026-11-26
# and 2026-11-27.
#
# **Attachments means App Statements, Bank Statements and Other Attachments
# together**, Paul's definition, and never the third on its own.
# ---------------------------------------------------------------------------

# The four things the classification call can say a document is. The receipt is
# one of them and takes the existing path unchanged; the other three are the
# Attachments. These words travel in the published item and in the change_kind
# note, so they are part of the contract with IntelliBooks Desktop.
KIND_RECEIPT = "receipt"
KIND_APP_STATEMENT = "app_statement"
KIND_BANK_STATEMENT = "bank_statement"
KIND_OTHER_ATTACHMENT = "other_attachment"
ATTACHMENT_KINDS = (KIND_APP_STATEMENT, KIND_BANK_STATEMENT, KIND_OTHER_ATTACHMENT)
DOCUMENT_KINDS = (KIND_RECEIPT,) + ATTACHMENT_KINDS

# The platforms an App Statement can come from. The values the capture app's
# sidecar already writes into statements.platform.
APP_STATEMENT_PLATFORMS = ("uber", "bolt", "freenow")

# ---------------------------------------------------------------------------
# The client_folders firm setting. D6 of
# `2026-11-29_NOTE_client_folder_structure.md`, Paul's decision of 2026-11-29.
#
# The keys, the tokens, the platform display map and the rules for a value live
# in `worker/client_folder_template.py`, which imports nothing from this
# repository, so `migrate_2026_11_29_client_folders.py` can read a firms.json
# this module would refuse. They are named here as well so that every other
# module keeps reading them off `config`.
# ---------------------------------------------------------------------------
from worker.client_folder_template import (  # noqa: E402
    CLIENT_FOLDER_KEYS,
    CLIENT_FOLDER_TOKEN_RULES,
    CLIENT_FOLDER_TOKENS,
    FOLDER_APP_STATEMENTS,
    FOLDER_BANK_STATEMENTS,
    FOLDER_CAPTURE_REPORTS,
    FOLDER_HANDOVER_PACK,
    FOLDER_HMRC_SUMMARIES,
    FOLDER_OTHER_ATTACHMENTS,
    FOLDER_RECEIPTS,
    PIPELINE_OWNED_CLIENT_FOLDERS,
    PLATFORM_LABELS,
    TOKEN_PACK_DATE,
    TOKEN_PLATFORM,
    TOKEN_TAX_YEAR,
    TAX_YEAR_FORMAT_FIELD,
    TAX_YEAR_FORMATS,
    parse_block as _parse_client_folders_block,
    parse_tax_year_format as _parse_tax_year_format,
)

# The fifth key `IntelliBooks-Desktop-v3.html` and this module both have to know,
# held for CLIENT_TOP_FOLDER_FIELD's reason.
CLIENT_FOLDERS_FIELD = "client_folders"

# The client_folders key each Attachment kind is copied into.
ATTACHMENT_CLIENT_FOLDERS = {
    KIND_APP_STATEMENT: FOLDER_APP_STATEMENTS,
    KIND_BANK_STATEMENT: FOLDER_BANK_STATEMENTS,
    KIND_OTHER_ATTACHMENT: FOLDER_OTHER_ATTACHMENTS,
}

# Where an Attachment item is published: a subfolder of the exchange folder,
# Intellibills\Incoming\Attachments\. Paul's answer of 2026-11-26 to question 4.
# IntelliBooks Desktop's inboxItems() takes only top-level .json files, so
# today's Desktop does not take an Attachment item in as a receipt. A name
# composed at call time onto INTELLIBOOKS_PUBLISH_DIR rather than a Path
# constant, for DELIVERY_FOLDER_NAME's reason: it inherits that constant's test
# redirect with nothing to add to any list.
ATTACHMENTS_EXCHANGE_FOLDER_NAME = "Attachments"
# The publish_events destination for an Attachment item, so its outcome is
# recorded the way a receipt's is, and the recovery sweep can find the ones that
# never landed.
ATTACHMENTS_DESTINATION = "intellibooks_attachments"

# The resolution note IntelliBooks Desktop writes to change a document's kind.
# Paul's answer of 2026-11-26 to question 7. Not about a receipt, so app.py hands
# it to worker/attachments.py before the receipt note parser runs.
CHANGE_KIND_ACTION = "change_kind"
# Delete on the Documents tab. Paul's decision of 2026-11-27: the Attachment's
# database row and its client folder copy go, and the archive copy stays, never
# moved or deleted. The same route as change_kind. Spelt as the other two
# deletions Desktop sends are, `rule_deleted` and `mapping_deleted`.
ATTACHMENT_DELETED_ACTION = "attachment_deleted"

# A receipts row whose document turned out not to be a receipt, and now lives
# as an Attachment under the same id. Paul's decision of 2026-11-27. A ninth
# receipts.status value, written only by the automatic retry when the classifier
# it now runs first says the document is not a receipt. It is in neither
# REVIEW_STATUSES in app.py nor find_failed_by_version()'s selection, so the
# document is never extracted as a receipt again.
RECLASSIFIED_STATUS = "reclassified"

# The classification call. Claude Haiku 4.5, Paul's decision sixteen of
# 2026-10-21, and the same model id classify_attachment() uses in the WhatsApp
# router, read 2026-11-27.
CLASSIFIER_MODEL = "claude-haiku-4-5-20251001"

# **Optional, and absence is not a refusal at start.** Paul's decision of
# 2026-11-27: with no key, every arriving document waits where it is, the email
# in INBOX and the file in the Receipt Inbox, and pipeline-status.json's
# last_error says how many are waiting and why. Nothing reaches the receipt
# extractor unclassified. A start-up refusal would stop the back-feed and the
# publishing as well, which have nothing to do with the classifier.
ANTHROPIC_API_KEY = (os.environ.get("ANTHROPIC_API_KEY") or "").strip() or None


def _is_single_folder_name(value: str) -> bool:
    """True when `value` names one folder and cannot escape its parent.

    **Not a search for slashes**, which is the check anyone writes first and it
    is not enough. `PureWindowsPath("IntelliBooks") / "C:"` is `C:`, so a bare
    drive letter carries no separator and still leaves the tree, and `..`
    carries none either and climbs out of it.

    Both flavours of PurePath are asked, because the fourth trap in `CLAUDE.md`
    is that a Windows path string has no leading separator on Linux. Asking only
    the native flavour would make this refuse on Windows and accept on the
    machine the cloud version runs on.
    """
    if value in (".", ".."):
        return False
    if "/" in value or "\\" in value:
        return False
    if pathlib.PureWindowsPath(value).anchor or pathlib.PurePosixPath(value).anchor:
        return False
    return pathlib.PureWindowsPath(value).name == value


def _publish_destination(firms: dict) -> str:
    """The folder name Intellibills publishes into, off the firm record.

    Sub-steps 10f.2 and 10f.4. **The setting is the leaf and nothing else.** The
    `IntelliBooks` level above it is composed in code below, because design
    document 18.2 gives that whole tree to IntelliBooks and a firm does not get
    to move somebody else's root. A value carrying a separator would compose
    into somewhere nobody looks, so it is refused rather than joined.

    **There is no default and no fallback**, which is `_client_top_folder()`'s
    reasoning: amendment 245 made both roots required and absolute, sub-steps
    10d.13, 10d.17 and 10d.19 removed silent fallbacks one at a time, and
    amendment 253 made all four SMTP settings required. A default would put the
    literal `"Incoming"` into this module, which is what 10f.2 exists to keep
    out of it. **What it costs is stated rather than discovered: a firms.json
    with no publish_destinations will not start the pipeline, and that includes
    a fresh checkout.**

    **The record is taken because there is exactly one, never because it is
    named**, as above. Local multi-firm is not built and will not be, Paul's
    decision of 2026-08-20 recorded as amendment 117.
    """
    where = (f"Set it on the Firm Settings page in IntelliBooks Desktop, which "
             f"writes {FIRMS_JSON}.")
    if not firms:
        raise RuntimeError(
            f"{FIRMS_JSON} names no firm, so {PUBLISH_DESTINATIONS_FIELD} "
            f"cannot be read and there is no default for it. It is the folder "
            f"under IntelliBooks that this pipeline publishes each receipt "
            f"into, per sub-step 10f.2. {where}"
        )
    if len(firms) > 1:
        raise RuntimeError(
            f"{FIRMS_JSON} names {len(firms)} firms, {', '.join(sorted(firms))}, "
            f"and one pipeline serves one firm, so which "
            f"{PUBLISH_DESTINATIONS_FIELD} to use cannot be decided here. Local "
            f"multi-firm is not built: see amendment 117 and section 1 of "
            f"2026-09-01_DESIGN_cloud_multi_firm.md. Leave one firm in the file."
        )
    firm_id, firm = next(iter(firms.items()))
    destinations = firm.get(PUBLISH_DESTINATIONS_FIELD)
    if not isinstance(destinations, dict):
        raise RuntimeError(
            f"{PUBLISH_DESTINATIONS_FIELD} on firm {firm_id} in {FIRMS_JSON} is "
            f"required and must be an object keyed by destination, holding at "
            f"least {INTELLIBOOKS_DESTINATION!r}. It read {destinations!r}. "
            f"There is no default: the folder this pipeline publishes into is "
            f"the firm's setting and is not written into the code, per sub-step "
            f"10f.2. {where}"
        )
    value = destinations.get(INTELLIBOOKS_DESTINATION)
    value = value.strip() if isinstance(value, str) else value
    if not value or not isinstance(value, str) or not _is_single_folder_name(value):
        raise RuntimeError(
            f"{PUBLISH_DESTINATIONS_FIELD}[{INTELLIBOOKS_DESTINATION!r}] on firm "
            f"{firm_id} in {FIRMS_JSON} is required and must be a single folder "
            f"name. It read {value!r}. It is a leaf, not a path: it sits under "
            f"IntelliBooks in the practice root, so a value carrying a "
            f"separator, a drive or a dot would compose into a folder nobody "
            f"looks in. There is no default, per sub-step 10f.2. {where}"
        )
    return value


def _client_copy_trigger(firms: dict) -> str:
    """When Intellibills writes a copy into the firm's client folder. F16, 10f.12.

    One of `publish`, `post` or `never`, and nothing else. **No default and no
    fallback**, which is `_publish_destination()`'s reasoning and this project's
    rule every other time: amendment 245 made both roots required and absolute,
    sub-steps 10d.13, 10d.17 and 10d.19 removed silent fallbacks one at a time,
    and amendment 253 made all four SMTP settings required.

    **A value that is none of the three is refused rather than treated as
    `never`**, and that is the case worth naming. Amendment 294 records the
    failure this guards from the other side: Desktop's select offers only the
    three, so a word hand-typed into `firms.json` loads there as blank and would
    be written back over on Save. Here it must not load at all, because a
    trigger the pipeline does not understand read as one it does is a document
    written into a client folder, and 18.2b says a copy is never withdrawn.

    **The case is exact.** Folding it would accept a value the control cannot
    produce and hide a hand-edited file, which is the thing the refusal is for.

    **What refusing costs is stated rather than discovered:** a `firms.json`
    with no `client_copy_trigger` will not start the pipeline, a fresh checkout
    included. That is why amendment 294 built the box and set the value before
    this reader existed.

    The record is taken because there is exactly one, never because it is
    named. Local multi-firm is not built, amendment 117.
    """
    where = (f"Set it on the Firm Settings page in IntelliBooks Desktop, which "
             f"writes {FIRMS_JSON}.")
    if not firms:
        raise RuntimeError(
            f"{FIRMS_JSON} names no firm, so {CLIENT_COPY_TRIGGER_FIELD} cannot "
            f"be read and there is no default for it. It decides when a copy of "
            f"a document is written into the firm's client folder, per sub-step "
            f"10f.12, and its values are "
            f"{', '.join(repr(v) for v in CLIENT_COPY_TRIGGERS)}. {where}"
        )
    if len(firms) > 1:
        raise RuntimeError(
            f"{FIRMS_JSON} names {len(firms)} firms, {', '.join(sorted(firms))}, "
            f"and one pipeline serves one firm, so which "
            f"{CLIENT_COPY_TRIGGER_FIELD} to use cannot be decided here. Local "
            f"multi-firm is not built: see amendment 117 and section 1 of "
            f"2026-09-01_DESIGN_cloud_multi_firm.md. Leave one firm in the file."
        )
    firm_id, firm = next(iter(firms.items()))
    value = firm.get(CLIENT_COPY_TRIGGER_FIELD)
    value = value.strip() if isinstance(value, str) else value
    if value not in CLIENT_COPY_TRIGGERS:
        raise RuntimeError(
            f"{CLIENT_COPY_TRIGGER_FIELD} on firm {firm_id} in {FIRMS_JSON} is "
            f"required and must be exactly one of "
            f"{', '.join(repr(v) for v in CLIENT_COPY_TRIGGERS)}. It read "
            f"{value!r}. There is no default: a trigger the pipeline does not "
            f"understand, read as one it does, writes a document into a client "
            f"folder, and section 20.1 says a copy is never withdrawn. The "
            f"case is exact. {where}"
        )
    return value


def _client_folders(firms: dict) -> dict:
    r"""The folders inside a client folder, off the firm record. D6, 2026-11-29.

    `{key: (segment, ...)}` for every key in `CLIENT_FOLDER_KEYS`, each a path
    relative to `Clients\{client_folder_name}\` that may carry tokens.
    `worker.filing.client_subfolder()` fills them. The rules for a value are
    `worker/client_folder_template.py`'s, so the migration reads them too.

    **No default and no fallback**, which is `_client_top_folder()`'s rule and
    its reasoning word for word: a default here would put the folder names back
    into this module, which is what D6 exists to take out of it. **What it costs
    is stated rather than discovered: a firms.json with no client_folders will
    not start the pipeline.** The block is written by the Firm Settings card in
    IntelliBooks Desktop, or by hand until that card carries it. This module
    never writes it.

    The record is taken because there is exactly one, never because it is named.
    Local multi-firm is not built, amendment 117.
    """
    where = (f"Set it on the Firm Settings page in IntelliBooks Desktop, which "
             f"writes {FIRMS_JSON}, or by hand in that file until the page "
             f"carries it.")
    if not firms:
        raise RuntimeError(
            f"{FIRMS_JSON} names no firm, so {CLIENT_FOLDERS_FIELD} cannot be "
            f"read and there is no default for it. {where}")
    if len(firms) > 1:
        raise RuntimeError(
            f"{FIRMS_JSON} names {len(firms)} firms, {', '.join(sorted(firms))}, "
            f"and one pipeline serves one firm, so which {CLIENT_FOLDERS_FIELD} "
            f"to use cannot be decided here. Local multi-firm is not built: see "
            f"amendment 117. Leave one firm in the file.")
    firm_id, firm = next(iter(firms.items()))
    return _parse_client_folders_block(firm.get(CLIENT_FOLDERS_FIELD), firm_id,
                                       CLIENT_FOLDERS_FIELD, FIRMS_JSON, where)


def _classifier_enabled(firms) -> bool:
    r"""Whether layer 5 runs for this firm. Step 10p part three, amendment 340.

    **Absent means off, and that is the difference from F16.**
    `_client_copy_trigger()` above refuses a firm record that does not carry its
    field, because a trigger the pipeline does not understand would write a
    document into a client folder and 18.2b says a copy is never withdrawn.
    **The risk here runs the other way**: the failure to prevent is the
    classifier coming ON for a firm that never asked for it, and that costs
    money per receipt. So a record written before this key existed reads as off,
    and no firm is switched on by an upgrade.

    **A value that is present and is not a JSON boolean refuses.** Absent is a
    decision nobody has taken yet; `"false"` in quotes is a decision somebody
    took and wrote down wrongly, and it is TRUTHY in Python, so reading it
    loosely would turn the classifier on for a firm whose record says the
    opposite. That is the one outcome this setting exists to make impossible.

    **No firm record at all reads as off rather than raising.** `load_firms()`
    and the three readers above already refuse an empty or ambiguous registry
    with better messages than this could give, and they run first. Reaching
    here with no firm means those were satisfied and this is not the place to
    say so again.
    """
    if not firms or len(firms) > 1:
        return False
    firm_id, firm = next(iter(firms.items()))
    if CLASSIFIER_ENABLED_FIELD not in firm:
        return False
    value = firm.get(CLASSIFIER_ENABLED_FIELD)
    if not isinstance(value, bool):
        raise RuntimeError(
            f"{CLASSIFIER_ENABLED_FIELD} on firm {firm_id} in {FIRMS_JSON} must "
            f"be a JSON true or false, or absent. It read {value!r}, which is a "
            f"{type(value).__name__}. Absent means off; a value that is present "
            f"and is not a boolean is a setting somebody wrote down wrongly, and "
            f"a string like 'false' is truthy in Python, so reading it loosely "
            f"would turn the classifier on for a firm whose record says the "
            f"opposite. It decides whether layer 5 runs, which calls OpenAI and "
            f"costs money per receipt. Set it on the Firm Settings page in "
            f"IntelliBooks Desktop, which writes {FIRMS_JSON}."
        )
    return value


def _ledger_check(firms) -> bool:
    r"""Whether the pipeline may read this firm's books and check the ledger. F21.

    **`_classifier_enabled()`'s account, followed rather than reinvented**, as
    the brief asks. Absent is off, so no firm is switched on by an upgrade and
    the boundary rule holds by default. A value present and not a JSON boolean
    refuses, because `"false"` is truthy in Python and reading it loosely would
    read the books of a firm whose record says not to.
    """
    if not firms or len(firms) > 1:
        return False
    firm_id, firm = next(iter(firms.items()))
    if LEDGER_CHECK_FIELD not in firm:
        return False
    value = firm.get(LEDGER_CHECK_FIELD)
    if not isinstance(value, bool):
        raise RuntimeError(
            f"{LEDGER_CHECK_FIELD} on firm {firm_id} in {FIRMS_JSON} must be a "
            f"JSON true or false, or absent. It read {value!r}, which is a "
            f"{type(value).__name__}. Absent means off; a string like 'false' is "
            f"truthy in Python, so reading it loosely would read the books of a "
            f"firm whose record says not to. Set it on the Firm Settings page in "
            f"IntelliBooks Desktop, which writes {FIRMS_JSON}."
        )
    return value


def _ledger_dir(enabled: bool):
    r"""The folder the ledgers are written to, or None when the check is off.

    **Off reads no variable at all**, so a pipeline that never turned the check
    on needs nothing new in `.env`. On, it is required and absolute, for
    `_required_root()`'s reasons, and there is no default.
    """
    if not enabled:
        return None
    value = os.environ.get(LEDGER_DIR_VARIABLE, "").strip()
    if not value or not pathlib.Path(value).is_absolute():
        raise RuntimeError(
            f"{LEDGER_CHECK_FIELD} is on for this firm, so {LEDGER_DIR_VARIABLE} "
            f"is required and must be an absolute path. It read {value!r}. It is "
            f"the folder the generated ledgers are written to, "
            f"C:\\IntelliBooks\\ledger on Paul's decision of 2026-11-20. Set it "
            f"in {BASE_DIR / '.env'}, or turn {LEDGER_CHECK_FIELD} off."
        )
    return pathlib.Path(value)


CLIENTS, CLIENTS_BY_ID = load_clients()
FIRMS = load_firms()
CLIENTS_ROOT = _client_top_folder(FIRMS)

# IntelliBooks' own top-level folder, per the tree in design document 18.2a:
# three folders under the practice root, one per owner. **Derived from
# PRACTICE_ROOT and deliberately not from INTELLIBILLS_ROOT**, which is two
# letters away and is a folder that already exists, so the wrong one would put
# published items in Intellibills\IntelliBooks\ and nothing would fail loudly.
# tests/test_publish_destination.py reads this assignment to hold that.
INTELLIBOOKS_ROOT = PRACTICE_ROOT / "IntelliBooks"

# Where each receipt is published, per sub-steps 10f.2 and 10f.4. One folder for
# every client: the client identity travels inside the item, per 10f.5.
#
# **Under INTELLIBILLS_ROOT from 2026-09-15, section 20.6 item 6, Paul's
# decision.** ~~INTELLIBOOKS_ROOT / _publish_destination(FIRMS)~~ The exchange
# folder has Intellibills at both ends: the only writer anywhere is
# `publish_receipt()` in `worker/publish.py`, and the only readers are the
# Receipts tab and the Review queue, which are Intellibills' front end. **Both
# ends are Intellibills, so the folder sits in Intellibills' tree.**
#
# **The constant keeps its name.** Renaming it is not part of this change and
# the name is what `worker/publish.py` and six test fixtures read.
#
# **The two roots are two letters apart and this line now uses the other one.**
# `tests/test_publish_destination.py` reads this assignment and holds it, and
# that guard was written the other way round on 2026-09-09 to stop exactly this
# substitution happening by accident. It is made deliberately here and the guard
# is turned round with it rather than deleted.
INTELLIBOOKS_PUBLISH_DIR = INTELLIBILLS_ROOT / _publish_destination(FIRMS)

# When a copy of a document is written into the firm's client folder. F16,
# sub-step 10f.12. Read here rather than at each use, so a bad value stops the
# pipeline at import instead of being met one receipt at a time.
CLIENT_COPY_TRIGGER = _client_copy_trigger(FIRMS)

# The folders inside a client folder, D6. Read here for CLIENT_COPY_TRIGGER's
# reason: a bad value stops the pipeline at import rather than one document at a
# time. Whether the stored paths still match it is a second question, asked by
# worker/client_folders_guard.py when the pipeline starts.
CLIENT_FOLDERS = _client_folders(FIRMS)

# How {tax_year} is written as a folder name, D17b of
# 2026-11-29_NOTE_client_folder_structure.md, Paul's decision of 2026-11-29.
# `short`, `long` or `ye`; absent is `short`, which is what every folder holds
# today. The folder name only: determine_tax_year() keeps returning 2026-27.
# Pipeline-owned under D6's guard, so worker/client_folders_guard.py records it.
# _client_folders() above has already refused an empty or ambiguous registry,
# so the one record is taken here without saying that again.
TAX_YEAR_FORMAT = _parse_tax_year_format(
    next(iter(FIRMS.values())).get(TAX_YEAR_FORMAT_FIELD),
    f"{TAX_YEAR_FORMAT_FIELD} on the firm record in {FIRMS_JSON}")

# Whether layer 5 runs, per firm. Step 10p part three. Read here rather than at
# the construction site, so a bad value stops the pipeline at import instead of
# being met one receipt at a time, which is CLIENT_COPY_TRIGGER's reason too.
CLASSIFIER_ENABLED = _classifier_enabled(FIRMS)

# F21, read here for the same reason. **Read at start, so turning it on or off
# takes effect at the next pipeline start**: firms.json is not re-read on a
# poll, unlike clients.json.
LEDGER_CHECK = _ledger_check(FIRMS)
LEDGER_DIR = _ledger_dir(LEDGER_CHECK)

# Created at import, which means a casual `import config` makes these folders.
# Only the new locations appear here: the old block created IntelliBooks\Backups\,
# so any import put that folder back after the move. Neither Receipt Inbox\,
# Review\ nor Resolutions\ is created here, as before, because the code that
# writes them creates them on demand and the tests that assert that must start
# without them.
#
# **This block sits below every check in the module, and that is the point.**
# Paul's instruction, 2026-09-07. It was 240 lines higher until then, above
# load_clients() and load_firms(), which was correct for as long as every
# refusal came before it: both roots and all four SMTP settings are still
# checked far above. _client_top_folder() broke that, because it needs
# FIRMS_JSON and load_firms(), so an installation with no client_top_folder
# built five directories and then refused. It is the property _required_root's
# docstring states in its own words: the check is the definition, so it cannot
# run after the folders are made.
#
# Moving the block down was chosen over moving the two registry loaders up. The
# loaders read files and handle a missing one, so nothing here depends on the
# folders existing, and this is six lines moved against roughly ninety, with
# _read_registry() left beside load_clients() where it belongs.
#
# tests/test_client_top_folder.py::test_every_refusal_sits_above_every_mkdir
# reads this module's AST and holds the ordering, so a refusal added above this
# block later cannot quietly go back to making folders first.
INTELLIBILLS_ROOT.mkdir(parents=True, exist_ok=True)
FILES_DIR.mkdir(parents=True, exist_ok=True)
BACKUPS_ROOT.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)
# Sub-step 10f.2. Nothing else creates it: the front end does not create the
# folder it drains, and the pipeline is its only writer, so an absent folder
# would show up as the first publish failing rather than as a missing folder.
#
# **This line is also section 20.6 item 7.** It made `IntelliBooks\Incoming\`
# and now makes `Intellibills\Incoming\`, because the constant above moved. The
# mkdir moves with the constant rather than being a second thing to change, and
# no import creates the old folder any more. **Deleting the live
# `IntelliBooks\Incoming\` is Paul's and is not done here.**
INTELLIBOOKS_PUBLISH_DIR.mkdir(parents=True, exist_ok=True)
# Step 10r, for INTELLIBOOKS_PUBLISH_DIR's reason one line above. Both export
# scripts call mkdir on their own output folder before writing, so this is not
# what makes them work; it is what stops an absent folder showing up as the
# first export failing on a machine that has never run one.
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _registry_mtime():
    """The registry file's modification time, or None if it is not there yet."""
    try:
        return CLIENTS_JSON.stat().st_mtime_ns
    except OSError:
        return None


_CLIENTS_MTIME = _registry_mtime()


def reload_clients_if_changed() -> bool:
    """Re-read clients.json if it has been written since the last read. 10d.35.

    Returns True when the registry in memory was replaced.

    The pipeline polls until the process ends, and the registry used to be read
    once at import, so a client registered while the pipeline ran was invisible
    to it until a restart. Called at the top of each process_once().

    Two conditions, both required by the sub-step, and both are the reason this
    is not a one-liner:

    - A failed parse keeps the registry already in memory. It logs an error and
      returns False. It never empties the registry and never raises, because
      this runs inside the poll loop and an exception here would end the run
      that was about to process real receipts.
    - The writer writes temp-and-rename, or its equivalent. IntelliBooks Desktop
      writes through createWritable(), which commits on close, so the file is
      never observed half written. Intellibills does not write this file at all.
      The mtime is only re-stamped once the new content is in place either way.

    A file that has been deleted, or has not been placed yet, is a change like
    any other: the mtime moves to None and the registry becomes empty, which is
    honest. Nothing then resolves, and every receipt becomes a Review item.
    """
    global CLIENTS, CLIENTS_BY_ID, _CLIENTS_MTIME
    current = _registry_mtime()
    if current == _CLIENTS_MTIME:
        return False
    try:
        clients, clients_by_id = load_clients()
    except Exception as exc:
        # Deliberately does NOT move _CLIENTS_MTIME, so the next poll tries again
        # rather than treating a half-written or broken file as read.
        logger.error(
            f"could not re-read {CLIENTS_JSON}: {exc}. Keeping the "
            f"{len(CLIENTS_BY_ID)} client(s) already in memory and carrying on."
        )
        return False
    CLIENTS, CLIENTS_BY_ID = clients, clients_by_id
    _CLIENTS_MTIME = current
    logger.info(f"client registry re-read: {len(CLIENTS_BY_ID)} client(s)")
    return True


def get_pipeline_version() -> str:
    """Return git short-hash as pipeline version for retry tracking."""
    import subprocess
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=BASE_DIR
        ).decode().strip()
    except Exception:
        return "unknown"


def check_git_status_on_startup() -> None:
    """Warn if there are uncommitted changes when app starts."""
    import subprocess
    import logging
    logger = logging.getLogger(__name__)
    try:
        status = subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=BASE_DIR
        ).decode().strip()
        if status:
            hash_val = get_pipeline_version()
            logger.warning(
                f"uncommitted changes detected at startup; "
                f"pipeline_version={hash_val} may not reflect working tree. "
                f"Changed files: {len(status.splitlines())} file(s)"
            )
    except Exception:
        pass  # git might not be available, continue anyway
