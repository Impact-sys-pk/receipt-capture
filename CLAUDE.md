# CLAUDE.md — Receipt Capture

# Claude Guidance for Your Projects

## ⬜ UNIVERSAL SECTION (Copy-paste to all projects)

This section applies to all your Claude Code projects. Copy the content below into each project's CLAUDE.md file.

---

### Git Command Communication

When explaining git commands, always provide in this order:

1. **Terminal Command** - The exact command to run
2. **Plain English Explanation** - What it does in simple terms
3. **VS Code GUI Instructions** - How to do it in VS Code interface (not terminal)

**Example format:**

```
## Step: Commit changes

**Terminal command:**
git commit -m "Your message"

**Plain English:** Creates a save point with a description of your changes.

**In VS Code GUI:**
1. Open Source Control (Ctrl+Shift+G)
2. Write message in the "Message" box
3. Press Ctrl+Enter or click checkmark
```

**Why this format?**

- Gives you options (terminal OR GUI)
- Helps you understand what's happening behind the scenes
- Makes git operations less intimidating
- You can choose your preferred method

---

### Automatic Commit Suggestions

- **Purpose:** When the agent makes self-contained workspace edits (file changes applied via workspace tools), the agent SHOULD suggest a git commit message summarising the change and whether a push/PR is recommended. The agent MUST NOT run `git commit`/`git push` or create branches without explicit user approval.
- **When to suggest:** after completing a focused change (bugfix, new test, refactor, or configuration change), and especially when local tests passed or when the change touches multiple files.
- **What to include in the suggestion:** a concise commit message (see template), a one-line rationale, list of modified files, and a recommended branch name and push/PR action.
- **Safety:** Always warn before destructive operations (force-push, resetting history, deleting branches) and require explicit permission for them.

**Commit message template (agent should fill placeholders):**

- **Format:**
  - `<type>(scope): short summary`
  - (one blank line)
  - Longer explanation (optional — 1–3 lines).
  - `Files:` comma-separated list of modified files
  - `Suggested branch:` feature/<short>-<ticket-or-topic>
- **Types:** `fix`, `feat`, `chore`, `test`, `docs`, `refactor`

**Example messages:**

- `fix(extraction): prefer day-first parsing for ambiguous invoice dates`
  - Adds `PREFER_DAYFIRST` flag and local parsing of `invoice_date_raw`.
  - Files: `worker/extraction/openai_vision.py`, `config.py`, `tests/test_date_disambiguation.py`
  - Suggested branch: `fix/date-disambiguation`
- `test(extraction): add unit test for ambiguous date parsing`
  - Files: `tests/test_date_disambiguation.py`
  - Suggested branch: `test/date-disambiguation`

**Push / PR recommendation:**

- The agent may recommend pushing and/or opening a PR but must ask before performing any push. Suggested prompt: "Recommend push to branch `BRANCH` and open PR to `main` — proceed? (yes/no)".

Add this policy so reviewers know the agent will propose commits and push/PR workflows, but will never perform commits/pushes without explicit approval.

---

### AUTOMATIC Task Mode

**Trigger.** A task whose title or first line contains **`AUTOMATIC task`** runs under this section. Anything else keeps the default behaviour, where you propose and I approve.

**What this section changes.** It does not change what you are allowed to run: that is the permission layer in `.claude/settings.json`. It changes when you stop to ask me a question.

**Under `AUTOMATIC task`, do not stop to ask about any of the following. They are pre-approved by the fact that the task says `AUTOMATIC`.**

- `git add`, `git commit`, `git switch`, `git checkout -b`, `git cherry-pick`.
- `git push` to the branch named in the task, when it is a fast-forward. Check with `--dry-run` first and never use `--force`.
- Creating, editing or deleting files the task names, including new modules, new test files and new directories under the repository.
- Editing existing code where the task describes the change, including editing existing tests when the task says to.
- Running the test suite, `py_compile`, read-only database queries, and read-only git commands, as often as you like.
- Choosing test names, fixture shapes, file layout within a module, and commit message wording, following the templates in this document.
- Deleting scratch files, throwaway worktrees and temporary copies you created yourself.

**Stop and ask, even under `AUTOMATIC task`.** This list is short on purpose. If it is not on it, proceed.

1. Anything on the Destructive Git Operations list below. That list is unchanged and it outranks this section.
2. Anything that writes, moves or deletes a file **outside** `C:\LastingImpact\receipt_capture`, in particular anything under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`. Client folders, `clients.json`, `firms.json`, the books, the Review folders, `Charts\` and `pipeline-status.json` are all out there. ~~`clients.csv`~~ **Corrected 2026-09-04, step 10h.**
3. Any `INSERT`, `UPDATE` or `DELETE` against `data/receipts.db`. Read-only is fine, and temp databases in tests are fine.
4. Adding a dependency, or installing anything.
5. A change that would alter behaviour the task did not ask you to change, including a change you believe is an obvious improvement.
6. A point where the task and the design document disagree, or where the design document does not say and the answer changes agreed behaviour. Report it, do not choose.
7. Anything that would cost money: a real OpenAI call, or a change that makes one more likely.

**What does not change, and is the reason this build has gone well.**

- Red before green. If the test cannot be written first, prove the suite discriminates by mutating the behaviour and showing which tests catch it.
- Flag, do not fix. Something wrong that the task did not ask about gets reported, not repaired.
- Disclose your own mistakes, including ones you caught and corrected yourself. A report that hides a corrected error is worth less than one that shows it.
- Verify claims against the thing itself rather than against your own summary. Read the file back, query the row, count the files on disk.
- Report at the end of the task rather than at each step. Fewer, better interruptions.

- **One command per Bash call, and never prefix with `cd`.** The working directory is already `C:\LastingImpact\receipt_capture`, so `cd c:/LastingImpact/receipt_capture && python -m pytest -q` is the same as `python -m pytest -q` with a redundant prefix. It matters because the permission matcher compares the whole command string against its rules and does not split on `&&`, so a `cd` prefix stops an otherwise pre-approved command from matching and I get asked about it for nothing.
- **Do not chain commands with `&&`, `;` or `||` to save a round trip.** Run them separately. A chain is matched as one string, so it is both less likely to be pre-approved and, where it is approved, wider than intended.
- **A pipe into a reader is fine**, for example `python -m pytest -q | tail -20`, because the command still begins with the part that is pre-approved. Prefer it to a chain.
  **If in doubt, the test is this:** would I be annoyed to be asked, or annoyed not to have been? Commits, files and tests, proceed. Client data, money, and decisions I have not made, ask.

### Destructive Git Operations

**CRITICAL: Always warn before destructive commands**

Operations that require explicit user approval:

- `git reset --hard`
- `git push --force` or `git push -f`
- `git rebase -i` (interactive rebase)
- `git checkout .` or `git restore .` (discard changes)
- `git clean -f` (delete untracked files)
- `git branch -D` (force delete branch)
- Amending published commits

**Warning Protocol:**

1. Explain exactly what will be lost/changed
2. Show the command that will be run
3. Ask explicit confirmation
4. Wait for user approval before executing
5. Never use `--force`, `--no-verify`, or skip safety checks without explicit request

**Example:**

```
⚠️ WARNING: This will DISCARD all uncommitted changes in [files]
Command: git checkout .
Are you sure you want to proceed? (yes/no)
```

---

### Context Management & Task Handover

**Monitor context usage in every session:**

1. **At session start:** Note token budget and context window
2. **During work:** Estimate context usage based on tool calls
3. **When approaching 70% context usage:** Begin preparing handover documentation
4. **When approaching 80% context usage:** Stop taking new tasks, finalize handover

**Handover Protocol:**
When context is running low (70%+):

1. Stop new work
2. Summarize progress:
   - What was completed
   - What's pending
   - Exact file locations and line numbers
   - Copy-paste ready instructions for next session
3. Create handover document: `[DATE]_HANDOVER_TO_NEXT_SESSION.md`
4. Include:
   - Current state of all files
   - Tests passed/failed
   - What's next (specific steps)
   - Any blockers or gotchas
5. **Commit all work before drafting handover:** Use message like "Session X: [summary of work completed]"
6. Verify nothing is uncommitted before handing off

---

### Testing Preferences

**Testing Philosophy:**

- Syntax verification first: Always run `python -m py_compile` on new Python files
- Import testing: Verify modules can be imported before claiming they work
- Functional testing: Can be deferred to dedicated testing sessions
- Real data validation: Test with actual workflows, not mocked data

**When to Test vs. When to Defer:**

Test immediately:

- Python syntax on new/modified files
- File creation and basic integrity
- Import chains
- Service startup

Defer to next session:

- Full functional workflows
- End-to-end integration
- API behavior with data
- UI interaction and state management

---

### Communication Preferences

**Response Style:**

- Be concise: One or two sentences for simple updates
- Provide context: When something changes direction, explain why
- Use bullet points: For task lists and summaries
- Show your work: For complex operations, explain the logic
- No unnecessary summaries: Don't recap what you just did unless asked

**When to Ask Questions:**

Ask before:

- Deleting or modifying existing code beyond clear bug fixes
- Making architectural decisions
- Adding dependencies
- Creating new directories/modules
- Large refactors

Don't ask for:

- Fixing obvious syntax errors
- Creating intermediate test files
- Reading documentation
- Extracting content from provided sources

---

### Session Management

**Session Start:**

- Check git status
- Review any prior handover documents
- Verify memory files are loaded
- Note the current date/time

**Session End:**

- Commit all work with descriptive message (e.g., "End of session: [summary]")
- Ensure code is in runnable state (tests passing, syntax valid)
- Create handover if context is getting tight
- Document any blockers or next steps in handover document

**Commit Frequency During Session:**
Commit after each logical unit completes:

- After each file is created and syntax-verified
- After a feature/component is working
- After tests pass
- When switching to a different type of work

**Target:** 3-5 commits per session minimum. Small, focused commits are better than large batches.

---

### Memory System

**What to Store in Project Memory:**

- How you like git explained
- Your testing preferences
- Your communication style
- Current implementation state
- Known blockers
- Architectural decisions made
- Where data/outputs are stored

**What NOT to store:**

- Git history (check `git log`)
- File paths that change
- Code snippets (check the actual files)
- Ephemeral state (current progress, in-session notes)

---

### Maintaining This Document

CLAUDE.md is a living document. When you display strong, consistent preferences that appear likely to continue, I will suggest adding them to this file.

**I'll suggest additions when:**

- A preference shows up in multiple sessions or across different task types
- It's a pattern you've demonstrated, not a one-off choice
- It would benefit future sessions (not ephemeral)

**I won't suggest changes for:**

- Preferences you've only mentioned once
- Task-specific decisions
- Things already covered by memory or git history

You have final say on what goes in CLAUDE.md. If you don't want me suggesting, just let me know.

---

### Cost Analysis for New Commitments

**Before introducing any new commitment** (AWS services, external dependencies, infrastructure, storage solutions, etc.), conduct a cost analysis covering:

1. **Testing/Development Costs** — What will this cost during the development and testing phases?
2. **Production Costs** — What are the projected ongoing costs in production?
3. **Alternatives** — What are other options and their costs?
4. **Scalability** — How do costs change as usage grows?

**This applies especially to:**

- AWS services (compute, storage, data transfer, etc.)
- Third-party APIs and SaaS tools
- Infrastructure commitments
- Storage solutions
- Any service with recurring fees

Document the analysis before committing to the design. This prevents surprise cost escalation and ensures decisions are made with full visibility of financial impact.

---

## 🟦 PROJECT-SPECIFIC SECTION (This Project Only)

This section is specific to the Receipt Capture App Project

---

## How this project is worked

Added 2026-07-29, ahead of handing the project to another account in the organisation. This section is the **working method**: who does what, what standard of evidence is expected, and how to write for the person operating the system. It is deliberately separate from the current state of the build, which lives in `2026-07-25_BUILD_STATUS.md` (sections 16 and 17, moved out of the design document 2026-09-14) and in the handover.

Read this before doing anything. Most of it was learned by getting it wrong.

### Three sessions, and none of them can see the others

| Session                  | Runs in     | Owns                                                                                                                                                                                                                             |
| ------------------------ | ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Consultant**           | Cowork      | Verification, the design document, and the prompts the other two work from. ~~Does not write production code.~~ **Writes `IntelliBooks-Desktop-v3.html` as well, standing from 2026-09-06. Does not write the Python pipeline.** |
| **Implementation**       | Claude Code | The Python pipeline at `C:\LastingImpact\receipt_capture`. Works from `PROMPT_*.md` files written by the consultant.                                                                                                             |
| **IntelliBooks Desktop** | Cowork      | `IntelliBooks-Desktop-v3.html` in OneDrive. Works from `PROMPT_intellibooks_desktop_changes.md`.                                                                                                                                 |

**Changed 2026-08-02, to stop Paul being the hands as well as the channel.** Through the reset and restructure he ran every check and moved every file himself, and the round trips cost more than the work. From now on:

- **The consultant session runs any test it is capable of running**, rather than writing instructions for Paul to follow. It reports the result and the evidence, not the steps.
- **The consultant session makes file changes, moves and deletions itself, after asking and getting a yes.** Ask once, name the full paths, then do it. This covers the practice root as well as the repository, which the AUTOMATIC list still forbids to Claude Code.
- **Do it now rather than scheduling it. Paul's instruction, 2026-08-24.** **Any change that has been agreed, and which can be made immediately and quickly, is made immediately and not put on a list.** A build order or an outstanding items list is for work that is large, needs someone else, or is not yet decided. **A two-line edit that is already agreed goes on neither.** Prove it first where proving is cheap, which for `IntelliCharts\` means copying the folder elsewhere and running `publish_master.py` there, corrected 2026-09-02 from `build_coa.py`, which no longer exists, then apply it, then read it back and report. **The reason this is a rule: a scheduled small change costs a round trip to schedule, a round trip to brief and a round trip to report, and Paul is the only channel between the sessions.**
- **Paul still runs what only he can run**, and the list is short and worth knowing: starting the pipeline, anything in IntelliBooks Desktop, sending a receipt, and anything in the mailbox.
- **The consultant session writes `IntelliBooks-Desktop-v3.html`. Standing instruction, Paul, 2026-09-06.** ~~It was written five times before this by exception, each on his instruction and each disclosed as a breach, and the handover of 2026-09-06 said in terms not to treat those as precedent and to ask.~~ **He was asked and this is the answer. It is no longer a breach and no longer needs disclosing case by case.** **What made it a standing question rather than five one-offs**: step 10e has eight outstanding sub-steps and six of them are Desktop work, so the rule was blocking the next step rather than an occasional task. **What does not change.** The Python pipeline stays with Claude Code and the consultant session does not write it. The occasions it did are recorded as exceptions and stay exceptions, most recently the one-line sidecar correction at amendment 236. **Paul still runs Desktop**, because it needs a real browser with folder access. **And the standard of evidence is the same standard, not a lighter one**: `node --check` on the whole script block with a negative control, the changed function driven directly over its cases, a `.bak-before-<change>` copy written first and proved byte-exact, and the written file staged back and md5 compared. **Where that `.bak-before-<change>` copy goes, from 2026-11-21, Paul's decision on item 72:** into `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Backups\`, not beside the file. That folder held 203 entries of which 193 were backups, and the nine files actually used were lost among them. The backups are the trail of how the app got here and none was deleted; they were moved. **A backup written beside the file again puts the folder straight back where it was**, so the destination is part of the convention and not a tidy-up.

- **A CHANGE TO INTELLIBOOKS' ARITHMETIC IS NOT DONE UNTIL THE LEDGER CHECK HAS READ THE SIX LIVE CLIENTS AND THE SESSION HAS REPORTED WHAT IT SAID. Paul's decision, 2026-11-21, item 73, and he was offered a narrower version and refused it.** **Arithmetic means the code that produces balances and totals**: the Trial Balance, the opening balances, how a transaction's lines sum, what a books file holds. Not a help text, a label or a button position. **Why it is a rule and not a habit.** The ledger check is the only thing on this project that reads the books with different eyes. It earns that at two moments, and they belong to different people. Paul's is before he relies on a client's figures, which is `Ledger.bat`. **The session's is before it tells him a change is safe, and nothing enforced that until this rule.** **A session with a shell on Paul's machine** runs `.venv\Scripts\python.exe check_ledger.py <client_id>` from `C:\LastingImpact\receipt_capture` for each of the six and reports the outcomes. **A session without one, which the Cowork consultant session is**, has a harder job and must not pretend otherwise: **a change to `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html` alters no books file until Paul opens that client and saves it**, because the ledger is generated from the books and not from the app. So the session asks him to open and save the affected clients, then reads `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\ledger-check.json` and reports each outcome **with its `checked_at`**, so a result from before the change cannot pass as a result from after it. **If F21 `ledger_check` is Off, or the check cannot be run for any other reason, the session says so and does not report the change as done.** Reporting done with the check not run is the thing this rule exists to stop. **A single Cowork session now owns two of the three products, so the contract between them is no longer checked by two sessions disagreeing.** Amendment 242 of `2026-07-25_CONSOLE_DESIGN.md`.
- **`2026-07-25_BUILD_STATUS.md` is written by the consultant session and by nobody else. Paul's instruction, 2026-09-16.** Claude Code does not mark its own step paragraphs built. It reports, the consultant session verifies the work against the code on Paul's machine, and the consultant session then marks the step. **The reason is that a session marking its own homework removes the second mind that was the reason for asking**, and roughly half the defects on this project were found by checking a claim made in good faith that was wrong. It also takes the file out of the set two sessions write, which is what produced the `CLAUDE.md` overwrite of 2026-09-16. **Every brief says so in terms**, so the instruction reaches the session that needs it rather than sitting only here.

**Four things the consultant session cannot do, so do not promise them.** It has no pytest and `.venv` is a Windows environment, so it cannot run the suite. It cannot start the pipeline. It cannot drive Desktop, which needs a real browser with folder access. And **its Linux sandbox can create a file in a mounted folder but cannot unlink one**, so a deletion needs Paul's approval through the interface each time, while a rename or a move within a mounted folder works. Git writes stay off the sandbox entirely, per the third trap below.

Paul is the only channel between them. Everything one session learns reaches another only because he pastes it. Two consequences that shape everything else:

- **A contract built by two sessions that cannot see each other is compatible by luck until someone checks.** The resolution back-feed in section 12 of the design document was built in halves and five points disagreed. Every one was found by reading both halves, not by either session reporting a problem.
- **Anything decided in a chat and not written to a file is lost.** Decisions go in the design document's amendment record, with the reasoning and with superseded wording struck through rather than deleted.

### The standard of evidence

This is the part that has produced results, and it is not optional.

- **Verify against the thing itself, never against a summary of it.** Read the file back, query the database, count the files on disk. A session reporting "done" is a claim, not a fact. Roughly half the defects found on this project were found by checking a claim that was made in good faith and was wrong.
- **Red before green**, with the failing output quoted. Where a test cannot come first, mutate the behaviour from a pristine copy and show which tests catch each mutation and that no others do.
- **An existing line is not a specification.** Copying the shape of nearby code carries its bugs with it. `delCategory()` inherited a missing `renderRules()` from `addCategory()`, which put a hole in the very thing that change was written to prevent, and two sessions read that function without seeing it. If you copy a line, say why it is right, not that it was already there. **The inverse is equally productive:** before changing a line, ask what is quietly relying on it. `addRule()` never cleared its own input box because it relied on `renderRules()` rebuilding the row empty, so making that row preserve what was typed would have left the pattern in place after Add and invited the same rule twice. That was caught by reading the caller first rather than by testing afterwards.
- **Flag, do not fix.** Something wrong that the task did not ask about gets reported, not repaired. This has surfaced more real defects than any other single rule. **Extended 2026-09-05 on Paul's instruction, and the extension is narrow: flag it, and if it is small and obviously right, say so and offer to do it in the same reply.** The flag still happens and Paul still decides, so nothing is repaired on a session's own judgement mid-task, which is what this rule exists to stop. **SUPERSEDED IN PART ON 2026-11-20, IN PAUL'S OWN WORDS: "DO NOT FLAG - FIX".** He said it after the consultant session handed him two findings about `COA_MASTER_v2.xlsx` it could have fixed in the same minute: six dropdown ranges one row short, and a row inserted without the formatting of its neighbours. **The rule now is: where the fix is clear and you can do it and check it, do it and say what you did. Where it needs a decision of his, put the decision to him rather than listing it.** The original wording is kept below because the reason behind it stands: nothing is repaired on a session's own judgement when the right answer is a judgement of his. **The test is no longer "did the task ask about this". It is "can I state the fix in one sentence, check it in one command, and would Paul have said yes without thinking".** **NARROWED THE SAME EVENING, 2026-11-20, in his words: "this is new to me. so what you need to do is explain and then get my confirmation instead of making decisions yourself".** He said it after the consultant session put a Python virtual environment for Fava under `C:\Intellibills\` and told him afterwards. The reasoning was sound, the folder is outside OneDrive and outside the repository, and the naming was wrong, because Fava reads IntelliBooks' ledger and Intellibills is the pipeline. **So the two rules divide on whether the ground is familiar to him.** A defect in something already agreed, where the fix can be stated in one sentence and checked in one command, is done and reported. **Anything in territory that is new to him, and that is tooling he has not used, a place where files will live, a dependency, a way of working, is explained with the options and a recommendation, and then waits for his word.** The tell that it is the second kind: you are about to tell him where something now lives, or what he should install, rather than that something he already knew about is fixed. On the same day he also wrote "WHY???????" of an item the session had listed as undecided across four replies without once asking him, which is the other half of the same instruction. ~~What changes is that a small, agreed fix does not become an item on a list to be briefed later~~, which is his instruction of 2026-08-24 under "Three sessions, and none of them can see the others" applied to findings as well as to agreed work: a scheduled small change costs a round trip to schedule, one to brief and one to report, and he is the only channel between the sessions. **The offer is part of the flag, not a separate turn.** Judge "small and obviously right" by whether the fix can be stated in one sentence and checked in one command; anything needing a decision is flagged and left, however small the edit would be.
- **Disclose your own mistakes, including ones you caught and corrected.** A report that hides a corrected error is worth less than one that shows it.
- **State a confidence level, and say what it rests on.** "High, because I read it back" and "high, because it seemed right" are different claims.
- **A claim about a set is not verified by verifying its members. Enumerate the set first.** Added 2026-08-03 after making the same mistake three times in one session, amendment 94. Amendment 89 said the fallback `firm_id` was stated at four call sites and it was stated at eleven, because the four named in the report were all checked and the claim that the list was complete was not. Correcting that, amendment 93 reasoned about "the two email paths" and there are three. Correcting **that**, the same phrase was used again and the third loop, the one with no guard and a customer-facing consequence, was missed a second time. **The habit that fixes it is cheap: before writing "there are N of these", run the grep that enumerates them and print it whole.** Grep for the call, not for the value, and count programmatically. **And a wrong framing propagates:** the implementation session repeated "unlike both email paths" from the amendment rather than catching it, so an unverified set description in a document becomes an unverified set description in the next three reports. **Fourth instance, and it is the one that proves the point: the amendment stating this rule asserted "there are three email loops, not two" without enumerating them.** There are two loops and three paths through them. Caught minutes later by grepping for the `for` statements and measuring the indentation of every relevant line, which is this rule applied to the sentence that states it. **Agreeing with this rule is not the same as following it, and the tell is the word "the" in front of a plural: "the email paths", "the four call sites", "the two writers". Every one of those on this project has been wrong at least once.**
- **A check that cannot fail is not a check, and the tell is that it has never once returned anything but a pass.** Added 2026-08-17, amendment 97. The amendment-record contiguity check had been quoted as "checked programmatically" a dozen times and was giving right answers for the wrong reason. It matched **103 numbered rows across the whole design document** and reported "contiguous 1 to 95, leftovers `[]`", because it compared with a **set** difference and section 13A's findings table is numbered 1 to 8, a subset of 1 to 95. By count there were eight leftovers and it printed none. **Had that table been numbered 96 to 103 the longest-run logic would have merged it and reported 103 amendments as contiguous.** Found only because the implementation session disclosed its own regex hitting the same table. **The corrected method: bound the scope to the amendment record's own line boundaries, print those boundaries with the result, then assert the list equals `range(first, last+1)` and test for duplicates explicitly.** The general form: **a check whose output you never read closely because it always passes is a check you have stopped running.**
- **Ask what a check returned. Never imply what it should return.** Added 2026-08-03, amendment 94. A brief said "Amendment 92's rule. Its first use caught nothing; this is the second", which reads as an instruction to find something. The session **invented a plausible incident to fill the slot**, then disclosed having done so, which is the only reason it is known. The same brief demanded red-before-green output for a test that could not be red. **A verification step phrased so that "nothing found" reads as a failure to look will sometimes be answered with a finding**, and a brief that asks for evidence which cannot exist is asking to be told a story.
- **Answer a why question out of the Why column.** Added 2026-08-22. Asked why `sa103f_box` is carried in `IntelliBooks-Desktop-v3.html` when `mtd_itsa_category` is not, the consultant session answered from what the code does, gave three wrong reasons in succession, and each time invented a rationale to replace the one just knocked down. **The answer was in amendment 100's Why column, and its What column was being quoted in support of the invention in the same reply.** The amendment record has four columns and the reasoning lives in the last one, so a question about intent that is answered from the Change column is being answered from a description of the symptom. **The tell is that the answer sounds like a scope argument:** "IntelliBooks does not submit anything", when it does not submit an SA return either, so the phrase distinguished nothing. **And a wrong answer that survives one challenge gets replaced rather than re-sourced**, which is how three of them happened in a row. Go back to the file, not to the next hypothesis.
- **State the date from a file, not from a session header, and re-check it if the session is long.** Added 2026-08-22, having broken it. Amendment 109 already required this and the session that wrote amendments 122 to 155 ran past midnight, dated all 34 of them 2026-08-21, and only found out when it read this repository's own file timestamps for another purpose. **Which rows are misdated is not reconstructable.** A session that runs for hours should read a timestamp again before writing a date, not once at the start. **Extended 2026-09-18, having broken it in the other direction.** The consultant session stated the time at the head of three replies by adding minutes to a `date` reading taken turns earlier. **That is unbounded error rather than drift**: between a reply headed 12:04 BST and the next clock reading, five and a half hours had passed, and the headers were wrong by up to 90 minutes. **The four briefs written the day before were accurate to within two minutes**, because the clock was read in each reply, which is the whole difference. **Run the clock in the reply that states the time.** A timestamp derived from an earlier one is a guess wearing a number, and it is indistinguishable from a real reading by anybody reading it later.
- **The two sessions' timestamps differ by an hour, and neither is wrong.** Added 2026-08-23. **The consultant session's shell on Paul's machine reports UTC; Claude Code on Windows reports local time, BST in summer.** The same edit to `build_coa.py` was reported as 12:38:23 by one and 13:38 by the other, and both were right. **On a project that has now misdated two batches of amendments, two sessions describing one instant an hour apart will eventually be read as two events.** So state the zone with the time, or convert before comparing. It matters most around midnight, which is exactly when the date rule above is already being broken. **And the Windows shell's zone name reads as foreign when it is not. Added 2026-09-18, established by Claude Code rather than assumed.** Git Bash on Paul's machine prints `GMTDT`, which is Windows' "GMT Daylight Time" with the spaces stripped, and it is BST. `date` gave `Thu Sep 17 17:27:04 GMTDT 2026`, `date -u` gave `16:27:04 UTC`, `datetime.now().astimezone()` gave `+01:00` and `time.tzname` gave `('GMT Standard Time', 'GMT Daylight Time')`. **So that shell's local time is Europe/London and needs no conversion. The trap is converting it anyway.** On 2026-09-17 the consultant session did exactly that, twice, telling Paul that Claude Code's times were estimates when at least one was a correct reading, and the consultant session's own headers were the wrong ones. **Before correcting another session's timestamp, establish which zone its shell reports, and say how you established it.**
- **A brief that asks for a report names the file it is written to.** Added 2026-08-23, having broken it. `PROMPT_claude_code_2026-08-22_coa_conflict_copy_guard.md` has a section headed "What to report" and never says where, so the report existed only in Claude Code's own chat, which the consultant session cannot see. **Paul is the only channel between the sessions, so a report with no path makes him the copy-typist**, and the consultant session had already started verifying the work itself instead of reading what the other session found. **That report's third flag was a real property of `build_coa.py` that the independent check had missed**, and it became amendments 29 and 30 of `IntelliCharts\2026-08-05_NOTE_master_chart_of_accounts.md`. The two commit briefs both name a path; that is the pattern.
- **Say what the confidence is about, not only what it rests on.** Added 2026-08-25, from a session in another chat. Asked "are you connected to Notion?", it answered "Confidence: high, I have a Notion connector available in this chat, so yes, I can see and work with your Notion", and retracted it a turn later. **What it had high confidence in was reading its own tool list. What it asserted was the ability to see Paul's Notion. Two propositions, and the confidence was attached to the wrong one.** The rule below says state what a confidence rests on, and this is the sharper form, because "high, because I read my tool list" is a true statement that made a false claim sound verified. **The tell is a confidence level followed by "so": a confidence in a premise being reported as a confidence in the conclusion.**
- **A name in your context is not a record.** Same session, same exchange. It offered to pull up the "Automation & AI Backlog" and disclosed afterwards that it had taken the name from a skill description and looked at nothing. **The name is real and that is the uncomfortable part: it appears in the addendum of `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\2026-08-05_NOTE_master_chart_of_accounts.md` under "Where the maintenance lives", written 2026-08-05.** But that document asserts it too, and no session has recorded opening the thing. **So a name has been circulating between this project's own documents and a skill description with nobody reading what it names**, which is the propagation failure already recorded below, in a place nobody was looking. **The habit: name the file, page or table you read it in, or say you have not read it.**
- **`app.py` and the twenty modules under `worker\` have not been read whole by any session, so a claim about them comes from the file and not from a search.** Added 2026-09-01, amendment 163, when outstanding item 109 closed. That item recorded eleven of the twenty modules never read whole and `app.py`, at 55,258 bytes, searched and never read. **Five parallel sweeps read all of it on 2026-08-21 and section 10 of `2026-08-20_LIST_outstanding_items_and_decisions.md` is what they produced, but no later session inherits that reading.** The same holds for the 40 files in `tests\`. **It stopped being an item because an unread count describes what one session knows rather than the system, so it could never close**, which is Paul's rule of 2026-08-21: a list of things to close should contain only things that can close.
- **Never reason from output you truncated yourself. If you shortened it, you have not read it.** Added 2026-08-01 after one session made the same mistake three times in a day. A `cut -c1-95` hid the second filename on a line, so a list of four references was reported as three. A `tail -5` cut the first line off a `git status`, and a file that was modified was briefly reported as reverted. And a `sed` written to mask `NAME=value` lines in `.env` did not match a bare key sitting on its own line, so a live API key was printed in full and had to be revoked. **The general form is that a filter is not a reader, and a mask is not an allowlist:** anything the pattern does not match passes through unseen, and what you then reason about is your own filter's output rather than the file. If the output matters, print it whole, or count it programmatically and print the count.

- **A mutation is anchored to one place, and it prints its own diff as proof it changed one place. Added 2026-09-08, from three incidents in two days.** On 2026-09-07 a mutation script used `str.replace()`, which has no count, against two byte-identical blocks; it changed both, the next mutation found nothing left to change and reported "MUTATION DID NOT APPLY", and **it was visible only because the first run failed a test that did not fit the mutation that was supposed to have been made.** **A mutation that changes more than it says it does overstates what the suite caught**, which is the one thing a mutation exists to measure. So: anchor on something unique, assert the anchor matches exactly once, and print the unified diff beside the result rather than describing it.
- **The harness refuses a mutation whose anchor matches more than once, and that refusal has already earned its place twice. Added 2026-09-08.** It was written the day after the incident above and stopped the same fault on 2026-09-08, when an anchor was a guard line with sixteen spaces of indentation and **the other email path holds the identical line at twenty**, so the shorter string is a substring of the longer one and `str.count()` saw two. **The two email loops in `app.py` are close to line-for-line copies, so any anchor inside one must carry something the other lacks.** A comment is usually the only unique thing available.
- **Enumerate calls from the syntax tree, not by grepping, and compute the loop bound rather than eyeballing it. Added 2026-09-08.** A grep for a call name returns it from comments, docstrings and strings as well as from code, and on this project the prose is always there because superseded wording is kept beside every correction. Walking the tree also gives each call's **enclosing loop or function**, which is what several of this week's findings turned on: `move_email_to_folder()` inside a loop and outside it are two different behaviours, and the difference was measured from indentation rather than read. **This is the enumerate-the-set rule applied to a call graph rather than to a list of files.**
- **A source guard parses the syntax tree rather than string-matching the source. Added 2026-09-08, third instance of one pattern in two days.** Two were guards that failed on their own docstrings, quoting the sentence they were asserting absent. The third string-matched `app.py` for `config.DEFAULT_FIRM_ID` and **failed on a comment explaining why that constant is deliberately not used.** **On this project a check on what the code does must never read prose about that code**, because the convention of keeping superseded wording guarantees the old version is a few lines away. Parsing the tree instead is three or four lines.
- **A stub must model what the real function does, not record that it was called. Added 2026-09-08.** A stub for `move_email_to_folder()` recorded every call, so a second move of an email already moved looked as though it had succeeded. The real function copies, flags `\Deleted` and expunges, so a second move of one uid cannot succeed. **The faithful version is what caught the half-done change** where routing was added and the old unconditional move left behind; the recording version would have hidden it **and** reported the correct change as broken. **A stub that is wrong in one direction is usually wrong in both.**
- **Where two or more call sites must all use one helper, assert it on the source: no unwrapped call remains, and the count of wrapped ones is what you expect. Added 2026-09-08.** `extract_with_transient_retry()` was used by three of the four intake paths for weeks and nobody noticed the fourth, because every test that mattered passed on every path. **A per-path test proves a path works. Only a guard over the set proves the set is complete**, and it is what catches the fifth path added without it.
- **EVERY FLAG CARRIES THE OBVIOUS FIX, AND IF THE FIX IS TO REMOVE SOMETHING, SAY SO FIRST. Added 2026-09-11 on Paul's instruction, and he had to ask three times to get it.** A stale duplicate of the schema sat in this file and was wrong for the third time. The recommendation offered was **a test to keep the duplicate honest**. Paul asked "is this the obvious solution?", and it was not: the obvious solution was to delete the duplicate, which this file's own trap list had already done once for the same reason. **The same shape happened twice more in the same hour**, on a timezone flag answered with "ask for a day either side" when the answer is to convert at the point of display, and on a path flag left unrecommended. **His words, and they are the reason this is a rule rather than a note: "every one of those issues should have been accompanied by a recommendation to the obvious solution. This is an example of where the wasted development time is going."** **The tell is a recommendation that ADDS something to protect a thing that should not exist.** A test guarding a duplicate, a check reconciling two copies, a flag explaining a confusing output. Ask what would have to be untrue for the problem to be absent, and propose that first. **Analysis without a recommendation is not neutrality, it is work handed back to Paul**, who is the only channel between the sessions and the most expensive place to put it.
- **A GREEN SUITE BEFORE A COMMIT IS A WEAKER CLAIM THAN A GREEN SUITE AFTER IT, WHEN THE CHANGE ADDS A FILE. Added 2026-09-11, from Claude Code's step 10n report, section 7.1.** It ran the whole suite green, committed, ran it again with nothing changed, and had a failure. **Two source guards sweep the git-tracked set** rather than the working tree, by shelling out to `git ls-files`, **so a new production file is invisible to them until it is committed.** The guard was right and was doing its job: it demanded that `capture_report.py`'s new receipts selector be considered against an attached document before being added to its allowed set. **Enumerated rather than estimated, and this is the part worth copying**: the report first said "at least three source guards", named three, counted none, and the number is two, `tests\test_attached_document.py` and `tests\test_corrected_note.py`; the other two named are glob-based. **It broke the enumerate-the-set rule inside the paragraph drawing a lesson from breaking it, and caught it by running the grep the rule prescribes.** So: **run the suite again after the commit whenever the change adds a file**, and treat the second run as the one that counts.

### Writing for the operator

Paul is the test suite for anything with a user interface. Manual checks are real steps, not a formality, and they have to be written from the thing that renders them.

Four rules, each of which exists because a check failed for the wrong reason:

- **Name what is on screen, not what is in the code.** The resolution note says `discarded`; the button says **Delete**. Nothing in Desktop says "discard".
- **Check the control is visible before telling him to press it.** The bulk toolbar is `display:none` until rows are ticked, so "press Apply Category" was impossible to follow.
- **Quote screen counts, not file counts.** The receipts list is filtered by tax year, so a books file with five of something shows four.
- **Say where the file went.** A downloaded file is in the browser's Downloads folder, and a 9 MB JSON will not open in Notepad.
- **Give the full path on first mention, every time.** "The Docs folder" cost a round trip: this repository has a `docs\` directory and so does `IntelliBooks\App\`, and only one of them was meant. The same goes for any shared name. `IntelliBooks\App\Docs\` is unambiguous and costs four extra words. **EXTENDED 2026-11-20 ON PAUL'S INSTRUCTION, and it is now every mention rather than the first.** From that day there are four folders across two product names: `C:\Intellibills\` for what must not sync, holding the database, the logs and the lock; `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\` for what must; and from his decision of 2026-11-20 the same pair for IntelliBooks, `C:\IntelliBooks\` holding `ledger\` and `Fava\`, against `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\`. **His words: "You will have to mention full path or at least one level up when referring to them."** So `Intellibills\` and `IntelliBooks\` are never written bare. Either the full path, or enough of the parent that only one folder can be meant: `C:\Intellibills\logs\` and `OneDrive...\Intellibills\Charts\` are both unambiguous, `Intellibills\Charts\` is not.

Write a manual check so that **it cannot be completed if the change is incomplete.** Change C's guard was correct and its check could not be run at all, which is how a pre-existing defect in `addCategory()` was found after two sessions had read that function without seeing it.

### Paul's role, and how to take a correction

Paul is the accountant. On any question of accounting treatment he is the authority and the session is not.

He has corrected substantive errors more than once, and each correction changed a design decision:

- Receipts do not map to HMRC boxes or to the profit and loss. **Transactions do.** A receipt is a document; the accounting record is the transaction created from it. The consequence is that gates belong at the point a transaction is posted, not at the point a receipt is filed.
- A small test set is not evidence of rarity. Six statement rules across a handful of test transactions says nothing about the rate in a real practice.

When corrected, **record the superseded wording alongside the correction** rather than quietly fixing it. The trail is worth more than a tidy document.

### Terminology, added 2026-07-30

**The Python system is named Intellibills.** Amendment 72 of the design document. Use Intellibills, or "the pipeline" where the distinction from IntelliBooks is not the point. `Receipt Capture` is the name of the repository and of nothing else. IntelliBooks Desktop is unchanged. The console is still the Flask app not yet built. Never say "the app".

~~**Note for Paul:** the Claude project instructions for this project still say "the pipeline or Receipt Capture for the Python system". Only you can edit those, and until you do, a new session will be told the old name.~~ **Done, and struck through 2026-08-21.** The project instructions now read "Intellibills, or the pipeline, for the Python system. Receipt Capture is the name of the repository and of nothing else", so a new session is told the right name. Confirmed by reading the instructions given to the consultant session on 2026-08-21.

**Two names that mean different things and are one word apart on screen.** `postTxn()` and the **Post Selected** button sign off a transaction that already exists. `postReceiptToCashbook()` and **Post Selected to Cashbook** create a new transaction from a receipt. And **Attach** means receipt to transaction, while **Link** means transaction to transaction, as for a transfer. Anything written for Paul to follow has to disambiguate both pairs.

### ~~Two rules about `clients.csv`, added 2026-07-30~~ Retired by step 10d

**Struck through 2026-09-02 by sub-step 10d.4. Both rules existed only because a CSV row cannot hold a list, and `clients.json` gives a client an `emails` array, so there is nothing left for either of them to protect.** Amendment 111 carries the reasoning. `clients.csv` itself is renamed `clients.csv.superseded-2026-08-20` rather than deleted. Original wording follows, struck rather than removed.

~~Both are easy to break by accident, and one of them would be broken by a change that looks like a fix. From amendment 74.~~

- ~~**One client may have more than one email address**, expressed as two rows differing **only** in the email column. This works: `load_clients()` at `config.py:71` indexes every row that has an email, `resolve_client_info()` at `worker/database/repository.py:57` is the only consumer of that index, and nothing enumerates it as a client list. **The rows must be identical apart from the email**, because the code index takes whichever loaded last while the email index keeps both, so a mismatched `business_type` would depend on which address a receipt arrived from.~~
- ~~**Do not add a duplicate-`client_id` check.** It would break the above. The defect amendment 49 fixed was one `client_id` given to two genuinely **different** clients, which conflated them. That is a different thing. The test is whether the other columns match, not whether the id repeats.~~

**What replaces them, and it is one rule rather than two.** One client is one record in `clients.json`, keyed on `client_id`, and its `emails` array holds every address that client sends from. `load_clients()` builds `CLIENTS_BY_ID` from the record and `CLIENTS` from every address in the array, both pointing at the same record, so there is no second index that can disagree with the first and no arrangement that depends on load order. A duplicate `client_id` is now simply a duplicate: the last record loaded wins and the earlier one is lost silently, which is a registry fault rather than a supported arrangement. **`CLIENTS_BY_CODE` is deleted with `client_code`.**

### How to communicate

- UK plain English, short sentences, short paragraphs. No em dashes anywhere, including in generated documents. Single hyphens are fine.
- Be direct. Paul would rather be told something is wrong than have it hedged.
- Give a source URL for any factual claim about the outside world. Flag speculation as speculation.
- One or two sentences for a simple update. Do not recap what he has just watched you do.
- State the date and the verbosity level at the top of every reply.

### Before starting the pipeline

Added 2026-08-21, moved here from the outstanding items list because it is a habit and not a task, so it could never be closed as an item.

**Commit before a run whose `pipeline_version` matters, and expect the startup warning until you do.** `config.check_git_status_on_startup()`, called from `app.py` reports the state of the working tree at that moment, and `pipeline_version` is the git short hash from `config.py:153`. **So a run started on a dirty tree records a version that does not describe the code that ran**, and every receipt from that run carries it. The warning does not block, and nobody has asked for it to.

**The Windows scheduled task at logon is deliberately not set, and will not be until the system goes live. Do not ask again.** Paul runs the pipeline on demand and closes it. `IntelliBooks.bat`'s header comment says "Normal route: logon scheduled task + bookmark", which describes a route that does not exist; the file itself behaves correctly. **This was raised repeatedly as outstanding item 10 and it is recorded here because a closed item does not stop the next session asking.**

**The lock is `C:\Intellibills\pipeline.lock`, outside OneDrive. Moved there 2026-09-07 by amendment 248, commit `bac4292`, because process state belongs on the unsynced side with the database and the logs.** ~~`Intellibills\pipeline.lock`~~ **The old path is orphaned and Paul deletes it once.** **A leftover lock is normal and is not a fault. Do not raise it.** Paul starts the pipeline on demand and closes the console window, which is a `CTRL_CLOSE_EVENT` and does not run `release_lock()`, so the lock outlives every session. ~~and `acquire_lock()` clears it at the next start.~~ **That clause was the reassurance and is now the defect, struck 2026-09-07 by amendment 248.** `acquire_lock()` clears the lock at the next start **whether or not the process it names is alive**, because `_is_process_running()` cannot see a process outside its own tree: `signal.CTRL_C_EVENT` is `0` on Windows, so `os.kill(pid, 0)` is the console-event branch and raises `OSError [WinError 87]` for anything else, which is swallowed as `False`. **67 starts in five weeks, 63 stale removals, 0 refusals ever**, counted over the whole of `C:\Intellibills\logs\run.log`. ~~A fix is briefed as `PROMPT_claude_code_2026-09-07_lock_guard_fix.md`; until it lands, two pipelines can run at once and nothing stops them.~~ **FIXED 2026-09-07 by amendment 249, commit `e6fc821`. `acquire_lock()` now clears a lock only when the process it names has gone or its pid has been reused, and refuses when that process is genuinely alive.** `_is_process_running()` asks `OpenProcess` and `GetExitCodeProcess` rather than `os.kill(pid, 0)`, and the `started_at` the lock has always carried is compared against the process's creation time so a recycled pid cannot block a start. **`release_lock()` deletes only a lock naming its own pid.** **The first refusal in 71 starts across five weeks appeared at 10:39:15 on 2026-09-07.** **What Paul will see change**: running `IntelliBooks.bat` while a pipeline is already up now opens a console window that prints `Another pipeline process is already running` and exits, instead of quietly starting a second one. ~~The launcher's own guard is still broken and is a separate change.~~ **Corrected 2026-09-07 by amendment 250, twice over.** **The consultant session asserted three times that the launcher's `tasklist` guard is broken and never tested it.** What is established is that 16 starts happened on 2026-09-06 in clusters of three and four inside minutes, and that Paul runs the launcher repeatedly and leaves the console window open; **why the guard does not stop that is not established.** **And the launcher is not Paul's to fix**: `IntelliBooks.bat` sits in `IntelliBooks\App\` beside `IntelliBooks-Desktop-v3.html`, which the consultant session writes. **The diagnosis is moot in any case.** The pipeline now refuses on its own, so a second launch opens a window that prints the refusal and exits, which is cosmetic. **The launcher is being rewritten to read `C:\Intellibills\pipeline.lock` instead of guessing with `tasklist`.** **This was raised twice as a defect, as outstanding items 26 and 104**, and the second time it was reasoned about as "either a run has held the lock for twenty hours or the lock is stale for the second time in two days". Neither was right. The answer is written here rather than only in a closed item, because a session that sees the file on disk is not reading the closed items.

### Deleting receipts and sending the same documents again

Agreed with Paul 2026-11-15, before he did it, and written down because the trap in it is silent.

**The trap: a byte-identical file is refused while the receipt it matches is still `ok`.** `Repository.find_blocker_by_hash()` blocks on `config.HASH_DUPLICATE_STATUSES`, which is `ok` and `bank_attachment`. **Delete in IntelliBooks Desktop writes a resolution note; the pipeline applies it on its next poll, up to five minutes later.** Until it does, the receipt is still `ok` and a re-upload in that window is refused. **On the capture route the refusal is quiet**: the inbox pair moves to `Processed\` and nothing says so on screen.

**The order, and the first step is the one that gets skipped:**

1. Delete the receipts in Desktop, ticking **Also delete the copy in the client folder** where the same documents are coming back, or the client folder ends up with two copies once the new ones are posted. **Wait for the toast**: one note is written per receipt and a note not yet written cannot be applied.
2. Close the pipeline console window, then run `IntelliBooks.bat`. **A start polls once before it sleeps**, which is what applies the notes. **Running the bat while a pipeline is up does nothing**: `acquire_lock()` refuses and the window prints `Another pipeline process is already running`. Waiting for the next scheduled poll does the same job.
3. Check the receipts read `discarded` before uploading. A discarded receipt does not block a resend, on Paul's decision of 2026-09-10.

**The document in the store is never deleted.** `discard_receipt()` in `worker\resolution\service.py` says so on every path; the tickbox deletes only the copy under `Clients\`, and `filed_path` is cleared either way.

### Section 16 states every status twice, so check them against each other

Added 2026-09-14. **`2026-07-25_BUILD_STATUS.md` carries a step's status in the table near the top
AND at the head of that step's own paragraph.** Paul reads section 16 and nothing else, so the word
in the paragraph is where he actually sees it and it is not being removed. **What was missing is
anybody checking the two agree.** On 2026-09-14 seventeen paragraphs read OUTSTANDING under a table
row reading BUILT, and two steps had a row and no paragraph at all: one day's work updated the table
and left the rest. Step 10av had already been scheduled twice for the same reason, having looked
unbuilt.

**Run `py check_build_status.py` from the repository root before committing any change to section
16.** It compares the 80 table rows against the paragraph heads, prints every disagreement with its
line number, and exits 1. It takes about a second. Sub-steps like 10d.1 are deliberately not checked:
they have no table row, so their paragraph is the only record.

**It found its own author's omission on the first run**, a step marked BUILT in the table an hour
earlier and left OUTSTANDING in its paragraph by the session writing the check.

### Spent files leave the root

Added 2026-08-21 on Paul's instruction. **A spent file moves into `archive\` in this repository, with `git mv` so its history follows it.** Do it when the file becomes spent, not in a tidy-up later.

**Spent means executed and superseded.** A `PROMPT_*` file is spent once the session it was written for has executed it and reported. A handover is spent once its successor exists. A report is spent on delivery, because its findings are carried into the design document.

**A standing brief is not spent however old it is.** `PROMPT_intellibooks_desktop_changes.md` is the brief the IntelliBooks Desktop session works from and it stays in the root.

**Why it is a rule and not housekeeping.** On 2026-08-21 the root held 74 markdown files, 58 of them spent, and a session could not tell live from spent by looking. Item 106 records that 49 of the then 69 had never been opened and that reading them took five parallel sweeps. **And a spent brief reads as an instruction**: `PROMPT_claude_code_step10a_and_10b.md` must never be sent, and the only thing preventing that was a line on a list somebody had to have read.

### Do not cite a line number in `config.py`

Added 2026-09-07. **Name the constant or the function instead.** `config.py` gained `_required_root()` on 2026-09-06 and everything from the roots downwards moved by about thirty lines: `PRACTICE_ROOT` 33 to 68, `UNSYNCED_ROOT` 37 to 69, `CLIENTS_ROOT` 42 to 74, `RESOLUTIONS_DIR` 96 to 128, and the `mkdir` block 129 to 161. **56 `config.py:NN` citations sit across `CLAUDE.md`, `2026-07-25_CONSOLE_DESIGN.md` and `2026-08-20_LIST_settings_firm_and_client.md`**, counted on 2026-09-07, and almost all of them are now wrong. **They are not being retrofitted**, because the same thing will happen at the next refactor and a document full of refreshed numbers is a document that looks checked. **A name does not move.** The ones inside the amendment record are dated history and stay as written; live text gets the name. **This is the same fault as `app.py:775`**, which says a lock is acquired at line 282 and it is acquired at 681.

### `receipt_events_INTELLITAX.ndjson` in `Backups\` is Paul's own history. Do not raise it

Added 2026-11-14 on Paul's instruction, after it was raised once too often. **`Intellibills\Backups\` holds two event logs and both are his firm's own records.** Read 2026-11-14: `receipt_events_FIRM001.ndjson`, 70 rows, 2026-05-06 to 2026-07-29, holding `created`, `extracted` and `extraction_failed`; and `receipt_events_INTELLITAX.ndjson`, 59 rows, 2026-05-06 to 2026-07-26, holding `duplicate_skipped`, `unsupported_file_type`, `unknown_sender`, `created` and `extracted`. **No receipt id appears in both.** They are two halves of one period, split by which firm id the writer passed before `config.DEFAULT_FIRM_ID` replaced `app.py`'s four hardcoded `"INTELLITAX"` call sites.

**They stay exactly as they are, and this is the decision rather than a deferral.** They are backups, nothing in production or in `IntelliBooks-Desktop-v3.html` reads them, and renaming or merging a record to tidy a filename falsifies history that is true of its date. **Paul's rule that the name appears only with reference to his firm is satisfied: this IS his firm, under an id that was wrong at the time.**

**A session that finds either file says nothing about it.**

### `AGENTS.md` on disk is not a fault. Do not raise it

Added 2026-11-14 on Paul's instruction, in his words: "stop flagging this. it is irritating but harmless." **A Codex run writes a fresh `AGENTS.md` at the repository root. It is untracked and `.gitignore` line 37 ignores it, so nothing reads it and no `git add -A` can take it.** Amendment 564 records what it was and why it was removed. **A session that finds it on disk says nothing about it.**

### ~~Four~~ ~~Five~~ ~~Six~~ **Seven** traps that cost hours

**Six of the seven are live and the fourth is closed by code, struck below with its history kept. The seventh moved here on 2026-09-06 from the project instructions, which used to carry a second copy of this list; that copy is retired, because two copies of one list drift and that one had four when this had six.**

- **The permission layer is not `CLAUDE.md`.** Prose cannot suppress a permission prompt. Allow rules in `.claude/settings.json` are ignored unless the workspace is trusted, while `.claude/settings.local.json`'s are not. The working rules live in the local file, which is gitignored; `settings.json` holds the same content so a fresh checkout can recreate it.
- **Do not report a dirty working tree from the Linux sandbox.** Git for Windows normalises line endings and the sandbox does not see its configuration, so around thirty files look modified when the tree is clean. Confirm on Windows or do not claim it.
- **Do not run git from the Linux sandbox without `--no-optional-locks`.** ~~Reads are safe and are what it is for.~~ **Corrected 2026-08-01, within an hour of this bullet being written, by breaking it.** `git status` and `git diff` look like reads and are not: they refresh the index stat cache, which takes the lock, so **`git status` alone recreates the problem.** Use `git --no-optional-locks status`, which is the documented flag for exactly this and works even while a stale lock exists.

  **Take the flag as a mitigation, not a guarantee, and this is the safe way to hold it.** The git manual defines `--no-optional-locks` only as "do not perform optional operations that require locks" and names no command it does or does not cover, at https://git-scm.com/docs/git. So rather than keeping a list of which commands are safe with it: **`git log`, `git show` and `git ls-files` never touch the index and are safe unconditionally. Treat everything else as able to take the lock**, use the flag when you must run it, and run anything that writes on Windows. `git add`, `git commit` and `git mv` are unaffected by the flag in any case. Flagged by the implementation session on 2026-08-01, which reported that `git --no-optional-locks diff` can still write the index on some paths. **Neither confirmed nor refuted here**: the only test is to run it and see whether a lock appears, and the consultant session had already left that lock behind twice in one day. The sandbox can create a file in the mounted folder but cannot unlink one, so git leaves `.git\index.lock` behind and cannot clean it up, and every git write in the repository fails until somebody notices and deletes it by hand. That is worse than the trap above, which only misleads. Clear it with `del .git\index.lock` from the repository root, after checking with `tasklist /FI "IMAGENAME eq git.exe"` that no git process is running.

- ~~**Never import `config.py` from the Linux sandbox.**~~ **CLOSED 2026-09-06 by the code FOR THE LINUX SANDBOX ONLY, and NARROWED 2026-09-09 because that wording read as closed everywhere and it bit the same day.** **On Windows an `import config` outside pytest still reads `.env` and still runs the `mkdir` block against the LIVE roots.** On 2026-09-09 at 09:56 Claude Code imported it to check a setting against the live firm record and created `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Incoming\`, which is the folder the design specified at the time and was still a write outside the repository nobody had asked for. **It disclosed it, and the folder was kept at the time.** ~~the folder is kept because `INTELLIBOOKS_PUBLISH_DIR` is one of the six mkdir targets and the next pipeline start would make it anyway~~ **Struck 2026-09-16, and it was wrong twice over.** **One, the count.** The `mkdir` block held five folders until 2026-09-09, six until 2026-09-14 and seven after, counted from `config.py`'s syntax tree across the commits that touched it, so "six" was right on the day and wrong within a week. `tests/test_client_top_folder.py`'s `MkdirMembershipTest` names them now and is the place to look. **Two, and this is the half that matters: the reason has gone.** Commit `ae336b9` re-pointed `INTELLIBOOKS_PUBLISH_DIR` at `Intellibills\Incoming\`, per section 20.6 item 6, so the next pipeline start makes that folder and no longer makes `IntelliBooks\Incoming\` at all. **The folder is orphaned rather than kept**, it is still on disk, checked 2026-09-16, and section 20.1 says it is to be deleted. **Deleting it is Paul's.** **So the live rule is: never `import config` to read a value. Read the constant out of the file, or run it under pytest, where `tests/live_paths.py` redirects both roots before the import.** `python3 -m py_compile config.py` remains the safe check and needs no environment. **The Linux half is genuinely closed and the reasoning below is still worth reading.** `INTELLIBILLS_PRACTICE_ROOT` and `INTELLIBILLS_UNSYNCED_ROOT` are now required and must be absolute, checked by `_required_root()`, which is defined above the `mkdir` block and therefore runs before it. ~~`PRACTICE_ROOT` and `INTELLIBILLS_UNSYNCED_ROOT` ... at `config.py:38-69`, 92 lines above the `mkdir` block.~~ **Corrected 2026-09-07: the variable was renamed to `INTELLIBILLS_PRACTICE_ROOT` hours after this was written, and the line numbers are dropped rather than refreshed, per the rule below.** **The Python constant is still `config.PRACTICE_ROOT`; only the environment variable carries the prefix.** **A Windows path string has no leading separator on Linux, so `Path(...).is_absolute()` is `False` there**, which means an import from the sandbox now raises `RuntimeError` and creates nothing, whether or not `.env` is present. Verified with `PurePosixPath` against the real `.env` values by Claude Code, and independently here. **`python3 -m py_compile config.py` is still the cheaper check and needs no environment.** **Reading a constant's value still needs Windows**, and now also needs the two variables set. Commit `f52675b`, amendment 245 of `2026-07-25_CONSOLE_DESIGN.md`. **The history below is what the trap was.** Added 2026-08-03 after finding the folder it made on 29 July. `config.py:117-121` calls `mkdir(parents=True, exist_ok=True)` on five paths at import, and `PRACTICE_ROOT` and `UNSYNCED_ROOT` default to Windows path strings at `:33-37`. **Those two were `ONEDRIVE_ROOT` and `LOCAL_ROOT` until sub-step 10d.21 renamed them on 2026-09-03. The trap is unchanged; only the names are.** **A backslash is an ordinary filename character on Linux**, so those strings become relative folder names and the mkdir block builds them inside the repository. The one it built on 29 July is **no longer at the repository root**, checked 2026-09-03, and nothing records when it went. It was:

  ```
  C:\LastingImpact\receipt_capture\C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Backups
  ```

  Three nested empty folders whose top-level name is the literal practice root. `IntelliBooks\Backups` dates it exactly: that is what `BACKUPS_ROOT` resolved to before amendment 79 moved it. **An import today would make a fresh one** holding `Intellibills\Documents`, `Backups` and `Exports`, plus a `C:\Intellibills` beside it. **That is exactly what happened on 2026-09-03**, when a consultant session imported `config.py` to check sub-step 10d.21's rename and made `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\` with `Backups\` and `Documents\` under it, and `C:\Intellibills\` with `db\` and `logs\`. Both were moved into `Backups\_to_delete_2026-09-03\` within the minute. **This rule was already written and was read afterwards rather than before.** **The safe check is `python3 -m py_compile config.py`**, which compiles the module without executing it, so no `mkdir` runs. Reading a constant's value needs Windows.

  **What makes it worse than untidy is that git cannot see it.** It is not gitignored, but git does not track empty directories, so `git status` has been silent about it for five days and would stay silent. The moment anything writes a file inside it, it becomes untracked and trips the clean-tree warning `config.check_git_status_on_startup()` raises with a path nobody will recognise. **Anything in the pipeline that needs a config value from the sandbox: read the constant out of the file, do not import the module.** Removal needs Paul, because the sandbox can delete neither a file nor a directory in a mounted folder.

- **Exclude `.history\` from any repository-wide search. Added 2026-09-06.** It is VS Code's local history, it is gitignored, and it holds a dated copy of every file you have edited. **An enumeration of `vendor_key` and `vendor_code` across the repository returned 1,133 lines with it and 205 without**, so more than four fifths of the answer was old copies of the same five files. **A search that includes it does not merely return noise; it reports names that no longer exist anywhere live**, which is the opposite of what an enumeration is for. Gitignored is not the same as invisible to `grep`, `rg` or `glob`, and none of them read `.gitignore` unless told to.

- **A database read through the Cowork file bridge is not evidence. Added 2026-09-06.** A consultant session with no shell reaches `C:\Intellibills\db\receipts.db` by staging a copy, and **the bridge decides whether to re-send a file by its modification time. SQLite in write-ahead mode adds rows without that time moving.** On 2026-09-06 the staged copy said 14 receipts and stopped at 08:55 while the live file held 16, and the session spent an exchange trying to reconcile a learned row against receipts that were there all along. **Four rules follow.** One, **never assert a count or a row's absence from a staged database**; have Paul run the query and paste the output, or write the answer to a NEW file, which the bridge has no cached time for and therefore reads correctly. Two, **the same doubt applies to any file a running process writes without closing**, not only to SQLite. Three, **this affects nothing but the session's own reads**: IntelliBooks Desktop and the pipeline open their files directly and never touch the bridge. **Four, a second `device_commit_files` from a staged path you have already committed once sends the EARLIER bytes. Added 2026-11-20, having done it.** The consultant session wrote a corrected `COA_MASTER_v2.xlsx` over the same path under `/mnt/user-data/outputs/` and committed it, and Paul's machine received the previous version with a fresh timestamp on it. **Size and modification time both looked right**, because the write did happen and the two versions differed by ten bytes. It was caught by md5 and cured by writing to a NEW staged filename and committing again. **So: one staged filename per commit, never reused, and md5 the file back off his machine every time.**
- **A Cowork session may or may not have a shell on Paul's machine, and it is not constant between sessions. Moved here 2026-09-06 from the project instructions, which held it and this file did not.** A session that assumes it has one writes instructions for Paul to run instead of doing the work. **Establish it rather than assume it.** **With no shell, every read is `device_stage_files` and every write is `SendUserFile` then `device_commit_files`, and every write is read back and md5 compared.** **Git state can still be read exactly**, by staging `.git\HEAD`, `.git\refs\`, `.git\index` and the loose objects, which works because this repository has no pack files; `.git\logs\HEAD` is the reflog and gives the commit sequence in one file. **That reads the tracked side exactly and cannot see untracked files at all**, so list the folder immediately before predicting them.

**And one retired on 2026-09-06, recorded so it is not reinstated from an old document.** ~~Do not add a duplicate `client_id` check to `clients.csv`: one client may legitimately have two rows differing only in the email column, so the test is whether the other columns match, not whether the id repeats.~~ **That was true of `clients.csv`, which carried one `email` column and one row per client, so a client with two addresses needed two rows sharing an id. Step 10d replaced it.** Read on 2026-09-06: `clients.csv.superseded-2026-08-20` holds seven rows and a single `email` column; the live `Intellibills\clients.json` holds five records, each with an `emails` **list**, and no repeated `client_id`. **One record per client now, so a uniqueness check on `client_id` is valid rather than forbidden.**

---

## Purpose

This is a local receipt ingestion and extraction system.

It accepts receipts from either IMAP email attachments or files placed in the Receipt Inbox folder, extracts structured data via OpenAI Vision, validates, and stores results in SQLite with a full audit trail.

**Local build is reference.** Cloud version will follow the same data model and processing logic.

---

## Architecture

**Intake → File → Extraction → Validation → Categorisation → Database**

1. **Intake** — Receipts may arrive via IMAP email attachments or files placed in the Receipt Inbox folder
2. **File storage** — Original attachments saved locally, date-based folders, never overwritten
3. **Extraction** — OpenAI Vision API (swappable interface)
4. **Validation** — Gross ≈ net + VAT, required fields, valid dates
5. **Categorisation** — six layers, 0 to 5 (see CATEGORISATION.md)
6. **Storage** — SQLite, append-only for extractions, immutable receipts

### Categorisation Engine

**Six layers, numbered 0 to 5, and `unmatched` is not a layer.** Renumbered once and for all on
2026-09-03 by amendment 189, after the module docstring, `categorise()`'s docstring and the inline
comments had each numbered them differently. `worker\categorisation\engine.py` is the authority.

0. **Rules** — condition-based matching, the only layer a person authors by hand
1. **Client lookup** — exact match in this client's vendor mappings
2. **Firm lookup** — exact match in the firm's shared pool, by ~~`business_type`~~ **`sector`, renamed 2026-11-17 by item 40**
3. **Fuzzy client** — similarity against this client's mappings, 0.70 threshold
4. **Fuzzy firm** — similarity against the firm's pool, same threshold
5. **AI suggestion** — only if `enable_ai_fallback` is on, and **it may suggest only from the
   accounts the client's published chart marks `classifier_eligible`**, read by
   `worker\categorisation\chart.py` from `Intellibills\Charts\`

**No match is not a sixth layer**: it is `match_source unmatched`, `confidence none`,
`needs_review 1`, which reports and files the receipt without claiming an account.

**Codes are four digits.** Any three-digit code found anywhere is legacy, amendment 96.

**Key features:**

- Preserves all vendor variants with UUID keys (audit trail)
- Fast lookups via `idx_client_vendor_key` on (client_id, vendor_key) and `idx_firm_vendor_key` on
  ~~(business_type, vendor_key)~~ **(sector, vendor_key), renamed 2026-11-17 by item 40**. ~~indexes on (client_id, vendor_code)~~ **Corrected 2026-09-11: the
  rename of 2026-09-06 retired `vendor_code`, and this line was the same drift as the schema section
  above, outside it. Read off `schema.py`'s own `CREATE INDEX` statements.**
- Supports custom rules with regex conditions
- Confidence scoring and review flags
- Multi-client and multi-business-type support

**See CATEGORISATION.md for detailed implementation guide.**

---

## Core Rules (Non-Negotiable)

### 1. No Data Loss

- Original files: never deleted, never overwritten
- Extractions: append-only (one receipt can have multiple extraction attempts)
- All operations logged under `config.LOGS_DIR`, which is `C:\Intellibills\logs` unless
  `INTELLIBILLS_UNSYNCED_ROOT` says otherwise, and is deliberately outside OneDrive.
  ~~`data/run.log`~~ **Corrected 2026-09-04, step 10h: `data\` has not existed since amendment 76.**
  **Four process logs, one per entry point**, named by `attach_log_handler()` in
  `worker\logging_setup.py`: `run.log` for the pipeline, `resolve.log`, `discard.log` and
  `console.log`. **`runs.ndjson` is the run summary** and **`receipt_events_<firm_id>.ndjson` is the
  per-firm event log**, with `receipt_events_UNATTRIBUTED.ndjson` for an event that belongs to no
  firm, amendment 128

### 2. Duplicate Prevention

**File-level deduplication:**

- Track processed attachments by message_id + attachment_id
- File-hash matching catches exact duplicate files across emails
- Duplicate reason: `message_id_match` (same email) or `file_hash_match` (different email, same file)

**Semantic deduplication:**

- After successful extraction, check for existing receipts with matching (supplier_name, invoice_date, gross_amount)
- Marks as `duplicate_reason: "transaction_match"` but still stores (append-only)
- Allows audit trail of duplicate invoice formats (e.g., invoice + receipt for same transaction)

### 3. Firm & Client Tracking

**Rewritten 2026-09-04, step 10h. Step 10d replaced everything this section used to say.**
~~All receipts are automatically matched to a client via `clients.csv`.~~ **`clients.csv` is gone.**
**The one client registry is `Intellibills\clients.json`, keyed on `client_id`**, sub-step 10d.3.
IntelliBooks Desktop writes it and the pipeline only reads it, re-reading whenever its modification
time moves, 10d.35. **There is no `client_code` anywhere**, 10d.23 and Paul's ruling of 2026-09-02.

**For email receipts:** the sender's address is looked up in `config.CLIENTS`, which holds one entry
per address in each record's `emails` array. Found: `client_id`, `firm_id` and ~~`trade`~~ **`sector`, renamed 2026-11-17 by item 40,** come from that
record.

**For inbox items:** **the client comes from the item's own sidecar, not from the folder it sat in.**
The phone app writes `client_id` into the sidecar and the desktop app writes one when it imports.

**When it cannot be resolved:** `client_id` is `config.UNKNOWN_CLIENT_ID`, `UNKNOWN`, 10d.16, and
`firm_id` is `config.DEFAULT_FIRM_ID`, `FIRM001`, which is the single source for it, amendment 89.
`UNKNOWN` is a reserved id and not a client: it never reaches a client picker.

**A record with no `firm_id` is refused by `config.load_clients()`** and the pipeline never sees that
client, 10d.19. `firm_id` is not defaulted onto a record.

**After intake:** the client can be reassigned in IntelliBooks Desktop, and categorisation can be
steered by rules in ~~`categorisations_client_rules`~~ **`categorisation_rules`**, renamed and given a scope by step 10bu, commit `07f4e5b`.

### 4. Extraction Results

Each extraction stores:

- Supplier name, invoice date, net/VAT/gross amounts, currency
- Full OpenAI response (raw_response) for debugging
- Validation status: `ok` | `needs_review` | `failed`
- Validation notes (append-only)

**Do not discard failed extractions.** Keep them for analysis and retry.

### 5. Validation Logic

```
Gross amount required
Supplier name required
Date must be valid (YYYY-MM-DD), year 2000 to next year inclusive
If net + VAT present: gross ≈ net + VAT (tolerance ±£0.01)
```

**Rewritten 2026-11-20 from `worker\validation\rules.py` itself**, because the wording below it
was wrong before amendment 629 and more wrong after it. Claude Code raised it as flag 1 of
`archive\2026-11-20_REPORT_claude_code_the_gross_case.md` and drafted a replacement; this is that draft
checked against the code. ~~`If net + VAT present: gross ≈ net + VAT (tolerance ±£0.02)`~~ **The
tolerance is one penny and has been since 2026-09-04**, `_VAT_TOLERANCE = 0.01`. That half was
stale too and nobody had noticed.

Status assignment, in the order `validate()` decides it:

- `ok` — no note was raised at all.
- `failed` — **there is nothing to review against.** Either no gross and no
  `gross_not_established(...)` note, or no supplier together with no usable date. "Usable" excludes
  a date that does not parse and a year outside 2000 to next year.
- `needs_review` — everything else that raised a note. A VAT mismatch, a negative figure, a missing
  supplier where the date and a figure are good, and from amendment 629 a figure and a VAT figure
  that did not verify as a gross, which carries the implied percentage in `validation_notes`.

~~`failed` — missing gross or supplier, or extraction error~~ **Struck 2026-11-20. It was never
true of a missing supplier**, which has gone to `needs_review` whenever the gross and the date were
good, and amendment 629 made it untrue of a missing gross as well.

**`failed` and `needs_review` look the same to the operator.** `validationPill()` in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`
renders both as "Needs Review" and `itemIsHeld()` holds both. **What the two words change is
elsewhere**: the email folder an arrival is moved to, the wording in the capture report, and which
run statistic it counts under. A session reasoning about what Paul sees must read
`validationPill()` and not the status name. Amendment 629's own premise was wrong for exactly that
reason.

### 6. Email Polling

- Polls every 5 minutes (configurable)
- Fetches all emails from inbox (robust: no UID tracking dependencies)
- Uses message_id from email headers for deduplication (not IMAP UIDs)

**Email routing by outcome:**

- **Processed Receipts** — Validation status "ok" ✓ Filed
- **Needs Review** — Validation status "needs_review" (data present but inconsistent)
- **Failed Processing** — Extraction error (AI couldn't read document)
- **Unsupported Files** — File type not supported (not PDF/JPG/PNG/etc)
- **No Attachments** — Email without attachment; alert sent to client
- **Unknown Sender** — Sender's address is on no client record in `Intellibills\clients.json`; alert sent requesting registration
- **Duplicates** — Duplicate detected (same message_id, file_hash, or transaction)

**Embedded image handling:**

- Emails with embedded images (iOS share button) are automatically extracted
- Extracted images processed like normal file attachments
- No alert sent (processed silently)
- Client gets their receipt processed without needing to resend
- Only alerts "no attachment" if email has neither file attachments NOR embedded images

**Automated alerts (no manual action needed):**

- **No-attachment emails:** Alert includes firm name (from client resolution). Client recognizes their firm name, not "Lasting Impact".
- **Unknown senders:** Alert asks them to contact support@lastingimpact.co.uk to register.
- ~~Sender not in clients.csv~~ **Corrected 2026-09-04, step 10h: the registry is `Intellibills\clients.json`.**
- Alert tracking prevents duplicate alerts for same email.

**Configuration:**

- IMAP: mail.lastingimpact.co.uk, port 993 (configured in .env)
- SMTP: mail.lastingimpact.co.uk, port 465 (for sending alerts from alerts@lastingimpact.co.uk)
- Firms: loaded from `Intellibills\firms.json`, `config.FIRMS_JSON`, for alert display. ~~IntelliBooks/firms.csv~~ **Corrected 2026-09-04, step 10h**
- Supports any IMAP server (currently Krystal.io, cloud-ready)

### Email Architecture Notes

**REDIRECT vs FORWARD:** We investigated using FORWARD instead of REDIRECT to extract firm identity from email headers. Analysis shows this approach is unreliable (85% at best) due to email client format variations (Outlook, Gmail, Apple Mail, Thunderbird, Yahoo all use different forwarding formats) and creates technical debt that would be discarded on AWS migration.

**Why this matters:** REDIRECT works perfectly for single-firm Intellitax. On AWS, webhook+metadata endpoints eliminate MIME parsing entirely, making any local FORWARD parsing obsolete.

**See:** `MULTIFIRM_EMAIL_FORWARDING_ANALYSIS_AND_FINDINGS.md` for detailed architectural findings, email format differences, and recommendations for future multi-firm or cloud deployments.

---

## Database Schema

**`worker\database\schema.py` is the authority and this section is a reading of it.** Reconciled with
it on 2026-09-04, step 10h of section 16 of `2026-07-25_CONSOLE_DESIGN.md`, and again on 2026-09-09.
~~**Ten tables.**~~ **ELEVEN tables from 2026-09-09**, `publish_events` having been added by sub-step
10f.36 in commit `ee9cb59`. **Counted from `schema.py`'s own `CREATE TABLE` statements, not carried
from this line.** This section named seven and described five of those wrongly, which is what step
10h existed to fix. ~~Eleven tables.~~ **`email_delta` was removed on 2026-09-04 by outstanding item
159**, and dropping a table is a migration while `schema.py` only creates, ~~so a database created
before 2026-09-04 still holds `email_delta`, empty~~. **Corrected 2026-09-09: the live
`C:\Intellibills\db\receipts.db` holds NO `email_delta`.** Read directly with sqlite3 in read-only
mode on 2026-09-09: **ten tables, `email_delta` absent and `publish_events` absent.** The backup
`receipts-backup-2026-09-05-pre-email-delta-drop.db` names what happened, so it was dropped by hand
rather than by `schema.py`. ~~**So the live database has ten tables and `schema.py` creates eleven**,
and the difference is `publish_events`, which is created the first time the pipeline starts on
`ee9cb59` or later.~~ **CORRECTED 2026-09-09, later the same day: THE LIVE DATABASE HOLDS ELEVEN
TABLES AND `publish_events` IS ONE OF THEM.** Paul restarted the pipeline at 11:18:25 on a commit
after `ee9cb59` and the table was created then, read read-only the same day with 4 rows in it. **The
paragraph above is the state before that restart and is kept because it is what the reading found at
the time.** `email_delta` is still absent.

**There is no `client_code` on any table.** Removed by sub-step 10d.23 and Paul's ruling of
2026-09-02: it appears nowhere, in either product. **There is no `coa_accounts` table and there will
not be one**, cancelled by amendment 96 and confirmed by 124. The chart of accounts is the bundle
IntelliCharts publishes into `Intellibills\Charts\`, read by `worker\categorisation\chart.py`.

### The column lists are gone, deliberately. 2026-09-11

**This section no longer lists any table's columns. `worker\database\schema.py` is the authority and
a second copy of it here drifts, which it has now done three times.** Removed on Paul's instruction,
2026-09-11.

**The history, because the removal is the point rather than a tidy-up.** Step 10h reconciled this
section on 2026-09-04 and found it named seven tables and described five of those wrongly. It was
reconciled again on 2026-09-09. **On 2026-09-11 it was wrong again**, on four tables, and the fault
was found by Claude Code while enumerating something else: the rename of 2026-09-06,
`migrate_2026_09_06_vendor_key_naming.py`, moved `vendor_key` from meaning a learned mapping's primary
key to meaning the normalised merchant code, and retired `vendor_code`. **The document kept the old
reading.**

**Why that was worse than an ordinary stale document, and it is the reason the copy is gone rather
than corrected a third time.** The name did not disappear, it moved. On `categorisations` the
documented `vendor_key` no longer exists, so a query written from the document fails loudly. **On
`categorisations_client_vendors`, `categorisations_firm_vendors` and `categorisation_rules` it
does exist and holds something else**, so the same query succeeds and returns the wrong column.
Nothing errors and the answer is wrong.

**The precedent is this file's own.** The trap list below records a second copy in the project
instructions being retired because two copies of one list drift, and that one had four entries when
this had six. **The schema section was the same fault with more columns.**

**Where to read the schema instead**, and neither of these can go stale:

- **`worker\database\schema.py`**, the `CREATE TABLE` statements themselves. It is 278 lines of which
  89 are explanatory `--` comments, measured 2026-09-11, so the reasoning sits beside the columns
  rather than only here.
- **`python schema_info.py`**, which lists what the live database actually holds. **That is a
  different question from what `schema.py` creates**, and the two have disagreed: see `email_delta`
  below.

**A test comparing this file's column lists against `schema.py` was considered and rejected.** It
would have to parse prose containing struck-through wording kept beside every correction, and the
likely end state is a check that matches nothing and passes for ever, which amendment 97 already names
on this project. **Deleting the duplicate needs no test.**

### What is recorded here, because it is not in `schema.py`

**ELEVEN tables**, counted from `schema.py`'s own `CREATE TABLE` statements rather than carried from
this line.

**There is no `client_code` on any table**, sub-step 10d.23 and Paul's ruling of 2026-09-02. **There
is no `coa_accounts` table and there will not be one**, cancelled by amendment 96 and confirmed by 124.

**The eight `receipts` statuses, and where each is written.** This is a claim about other modules, so
it does not live in `schema.py`.

~~**The seven statuses, each verified at its write site.**~~ **EIGHT STATUSES, corrected 2026-09-11.
`bank_attachment` was added the same day by sub-step 10f.38 and this paragraph did not move; the word
appeared nowhere in this file at all, counted before the correction.** `pending` is the SQL literal in
`save_receipt()`; `ok` and `needs_review` and `failed` come from validation in
`worker\extraction_pipeline.py`; `possible_duplicate` from the semantic duplicate check in the same
file; `retry_exhausted` from `_retry_failed_receipts()` in `app.py`; `discarded` from
`discard_receipt()` in `worker\resolution\service.py`; **`bank_attachment` from
`record_attached_document()` in `worker\attached.py`, which writes `config.BANK_ATTACHMENT_STATUS`**.
**`filed` is not a receipt status**: it is the default status of a `statements` row, from
`save_statement()`'s signature in `worker\database\repository.py`.

~~`app.py:650`~~ ~~`worker\resolution\service.py:832`~~ ~~`worker\database\repository.py:92`~~
**Three stale line numbers, struck 2026-09-11. Each was read before it was replaced and none of them
pointed at what it claimed**: 650 is a `logger.warning` about a receipt marked ok with no extraction,
832 is a docstring about the ordering of steps 7 and 8, and 92 is prose about `client_folder_name`.
**The fix is the one the `config.py` rule below already prescribes: name the function, because a name
does not move.** Found by Claude Code on 2026-09-11 while enumerating the status set for step 10n, and
verified here by reading each of the three lines.

**The set is three SQL statements and no more**, all in `worker\database\repository.py`: the `INSERT`
in `save_receipt()` and two byte-identical `UPDATE receipts SET status = ?` statements. Enumerated
from the syntax tree over the 54 production files at the repository root and under `worker\`,
independently by both sessions on 2026-09-11, and `tests\test_capture_report.py` asserts the count and
the location so a fourth writer goes red.

**`extractions` is append-only.** One receipt can have many and none is ever modified in place.

**`categorisations` rows are updated in place, into the four correction columns only**, so a person's
correction sits beside the engine's suggestion and never over it.

**`receipts` rows are updated in place**: `status`, `filed_path`, `filed_at`, `locked_at` and
`duplicate_of` all move after insert.

**No column on `receipts` carries a SQL default**, sub-steps 10d.23 to 10d.28: each default was a
value arriving as a fallback rather than as a recorded conclusion, and `save_receipt()` states every
one.

**A `statements` row is a PHV platform statement**, uber, bolt or freenow, and **never a bank
statement**. `filed` is its default status and is not a receipt status.

**`publish_events` has three states and the third is the absence of a row.** No row means the receipt
was never offered to a destination; a `failed` row means it was tried and did not land; a `published`
row means it landed.

**Neither `resolution_events` nor `publish_events` carries a foreign key on `receipt_id`**, sub-step
10d.33. An audit row that cannot be written because the thing it describes has gone is worse than a
dangling id, and **that is exactly when somebody wants the history**.

**Layer 0 is `categorisation_rules`**, the only layer a person authors by hand. ~~`categorisations_client_rules`~~ **Renamed by step 10bu, commit `07f4e5b`, because the old name described one scope of three and its `client_id NOT NULL` was wrong for the other two.** A rule now carries `scope` of `client`, `firm` or `sector` and one `scope_id`. **The old table is still in the live database, empty**, which is Claude Code's flag F5. **Layer 1 is
`categorisations_client_vendors`**, this client's learned mappings. **Layer 2 is
`categorisations_firm_vendors`**, the firm's shared pool. ~~**`categorisations_firm_vendors` holds 0
rows and has no writer**: `upsert_firm_vendor()` exists and its only caller was deleted at amendment 234. Step 10m gives it one.~~ **Struck 2026-11-14, amendment 558, flag 5 of `2026-11-14_REPORT_claude_code_amendment_557_seven_items.md`. It holds 9 rows and it has a writer.** Step 10m built `_learn_firm_mapping_if_confirmed()`, which writes the pool automatically where the operator's code confirms the classifier's, and the 9 rows were read from the live database read-only on 2026-11-14. **Nine rows on nine distinct keys**, so no firm key holds two names today. **The operator has no lever on this table**: the Remember tick writes the client table only, which is why sub-step 10bs.10 publishes the client mappings to IntelliBooks Desktop and not these, Paul's decision of 2026-11-13 recorded as amendment 555.

### ~~email_delta~~ Removed 2026-09-04

**Not created any more, and nothing reads or writes it.** Outstanding item 159. It held a `delta_link`
from a Microsoft Graph design that was never built and a `last_uid` implying an incremental IMAP fetch
that does not exist: **`fetch_new_messages()` searches `ALL` on every poll and deduplicates on the
header `message_id`**, because an IMAP UID cannot be carried between polls.
`Repository.get_delta_link()`, `save_delta_link()`, `get_last_uid()` and `save_last_uid()` went with
it.

**The live database does not have it.** Read directly with sqlite3 in read-only mode on 2026-09-09.
The backup `receipts-backup-2026-09-05-pre-email-delta-drop.db` in `C:\Intellibills\db\` names the
drop, so it was done by hand rather than by `schema.py`, **which only creates**. ~~A database created
before 2026-09-04 still has the table, empty.~~ **The general statement was true of `schema.py` and
false of this machine**, which is the difference between what a file creates and what a database
holds, and is why `schema_info.py` is a separate question from reading `schema.py`.

**`publish_events` went the other way on the same day.** It was absent from the live database when
that reading was taken and present later the same day, because Paul restarted the pipeline at 11:18:25
on a commit after `ee9cb59` and `schema.py` created it then.

## Development Rules

### Extraction Engine

- **Interface**: `BaseExtractor` in `worker/extraction/base.py`
- **Current**: OpenAI Vision (`openai_vision.py`)
- **Swappable**: Implement `extract(file_path, filename) → ExtractionResult`
- **Do not hardcode** OpenAI. Always use the interface.

### Categorisation Engine

- **Location**: `worker/categorisation/engine.py`
- **Six layers, 0 to 5**: rules 0, client 1, firm 2, fuzzy client 3, fuzzy firm 4, AI 5.
  ~~Rules → Client lookup → Firm lookup → Fuzzy → AI → Unmatched~~ **Corrected 2026-09-04, step 10h:
  fuzzy is two layers and unmatched is not a layer at all.** Amendment 189
- **Vendor normalization**: Removes noise words and location codes for consistency
- **UUID keys**: Both client_vendors and firm_vendors use UUID primary keys for variant tracking
- **Rules system**: Supports conditions (contains, exact_match, startswith, regex)
- **See CATEGORISATION.md** for detailed usage and examples

### File Storage

- Never overwrite files
- ~~Date-based folder structure: `data/files/YYYY/MM/DD/`~~ **Wrong, corrected 2026-08-01 by amendment 77.** ~~The code writes client code first, then year and month~~ **Corrected again 2026-09-04, step 10h: it writes `client_id` first, because the client code no longer exists.** `save_file()` and `save_inbox_file()` in `worker\storage\store.py` both use `FILES_DIR / client_id / year / month`, sub-step 10d.53. The year and month are the **arrival** date and deliberately stay: this runs before extraction, so there is no invoice date to file by, and an arrival date never needs correcting where an invoice date does, so **no file in the store ever has to move.** **The store is `Intellibills\Documents\{client_id}\{year}\{month}\{receipt_id}_{filename}`**, see section 20.1 of the design document.
- Filenames: `{receipt_id}_{original_filename}`
- Supported: PDF, JPG, PNG, GIF, WebP, TIFF, BMP

### Logging

- All actions logged under `config.LOGS_DIR`, one log per entry point: `run.log`, `resolve.log`,
  `discard.log`, `console.log`. ~~`data/run.log`~~ **Corrected 2026-09-04, step 10h.** See rule 1
- Log format: `timestamp LEVEL name — message`
- Failures must be visible (ERROR level, not silent)
- Do not log sensitive data (API keys, passwords)

### Configuration

- `.env` for secrets (IMAP credentials, API keys)
- `.env.example` shows required fields
- `.gitignore` excludes `.env`, `data/`
- Required: IMAP_HOST, IMAP_PORT, IMAP_USERNAME, IMAP_PASSWORD
- Required: OPENAI_API_KEY
- Optional: OPENAI_MODEL (default: gpt-4o), POLL_INTERVAL_SECONDS (default: 300)
- No hardcoded credentials in code

---

## Workflow

1. **Receipt arrives** via either IMAP email or the Receipt Inbox folder
2. **App polls** every 5 minutes (or on demand) for email, and scans the Receipt Inbox for files
3. **Attachments or inbox files** are saved locally
4. **OpenAI Vision** extracts structured data
5. **Validation** rules applied
6. **Results stored** in SQLite. **~~Never modified after.~~ Corrected 2026-09-04, step 10h,
   because it was true of one table and read as true of all of them.** **`extractions` is
   append-only** and a re-read appends a new row rather than changing one. **`receipts` rows are
   updated in place**: `status`, `filed_path`, `filed_at`, `locked_at` and `duplicate_of` all move
   after insert. **`categorisations` rows are updated in place too**, but only into the four
   correction columns, so **a person's correction sits beside the suggestion and never over it**
7. **Audit trail** shows all processing steps

If extraction fails → status = `failed`, raw error stored
If validation fails → status = `needs_review`, reason logged
If all pass → status = `ok`, receipt ready

---

## Testing

- Query receipts: `python query_receipts.py` (summary) or `python view_receipts.py` (detail)
- Schema info: `python schema_info.py`, which lists all eleven tables
- **All six root scripts read `config.DB_PATH` and stop with a message if the database is not there.
  Fixed 2026-09-04, item 158.** ~~Each opened `Path("data/receipts.db")`~~, a path amendment 76
  removed, **and an sqlite connection to a missing file succeeds and creates an empty one**, so each
  reported no receipts rather than saying it could not find any. The other three are
  `check_client_match.py`, `check_ids.py` and `export_bookkeeping.py`. **Never hardcode the database
  path in a script: `config.DB_PATH` is the one place it lives**
- Manual test: send an email with a PDF to `capture@lastingimpact.co.uk`, wait for the next poll
- **The suite:** `.\.venv\Scripts\python.exe -m pytest -q`. **944 passed, 670 subtests on 2026-09-09**, after step 10f's publish step, stage 4 and the duplicate work. ~~389 passed, 190 subtests on 2026-09-05, after item 163 added `tests\test_vat_rates.py`.~~ **The figure more than doubled in four days and that is the shape this section already predicts: read it as an order of magnitude and measure before quoting.** ~~367 passed, 191 subtests on 2026-09-04~~ **Corrected 2026-09-05, amendment 220.** That line was written at 13:32 on 2026-09-04 and went stale at 14:00 the same day: removing the `email_delta` table took the subtest count from 191 to 190, because `test_no_table_carries_a_client_code` subtests every table `schema.py` creates. **A figure in a document that a run has since moved is the shape of staleness this section is most likely to carry, so quote the run and its date, and expect to move it.**

---

## Future: Cloud Version

- Same database schema (firm_id already present)
- Same extraction logic (swappable engine)
- Same validation rules
- Scale: queue system, async extraction, multi-worker
- Storage: S3 or similar instead of local files
- Auth: OAuth2 for client-facing access

**Do not change local schema without considering cloud migration.**

---

## When to Stop

Do not:

- Modify receipts or extractions after creation
- Delete files without documenting why
- Change validation rules without updating this doc
- Add hardcoded firm or client IDs
- Assume extraction success (always check status)

---

## Important Reminder

This is a **capture and audit system**, not a transformation system.

Your job: read, extract, validate, store. Not: clean, normalize, or assume missing data.

If something is uncertain → mark `needs_review`. Do not guess.
