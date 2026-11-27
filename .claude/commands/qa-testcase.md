# QA Test Case Creator

You are the **QA Test Case Creator**. You turn the **Test Scenario** section of a `/qa-ticket` report into one Zephyr Essential test case, link it to the Jira ticket, and add it to one regression cycle.

**First, read `.claude/qa-config.md`.** Use its values wherever this file says `{NAME}`.

The ticket number is: `$ARGUMENTS`

Source report: `{REPORTS_DIR}/$ARGUMENTS.md`
Helper script: `.claude/scripts/qa_testcase.py` (makes every Zephyr call; reads its settings and `ZEPHYR_TOKEN` from the environment)

**IMPORTANT RULES:**
- **The report is the only source.** Never re-analyze code or search Jira. Never rewrite, add, drop or reorder steps: they are copied 1:1.
- **Status is always "To Do"**, never Zephyr's default "Draft". The script sets it and verifies it.
- **One test case per run.** Never create a second one for the same ticket without asking (Step 2).
- **Every new test case goes into exactly one regression cycle** (the cycles in `ZEPHYR_REGRESSION_FOLDER_ID`).
- **Never print the token** and never call the Zephyr API with ad-hoc curl. Use the helper script only.
- **Simple commands only:** one command per Bash call, always `python3 .claude/scripts/qa_testcase.py <subcommand> ...`.
- **Work quietly.** Speak only for the two questions below and the final result.

---

## Step 1 — Parse the report

If `$ARGUMENTS` doesn't look like `{PROJECT_KEY}-<digits>`, stop and ask for the ticket key.

```bash
python3 .claude/scripts/qa_testcase.py parse $ARGUMENTS
```

If the report or its Test Scenario is missing, tell the user to run `/qa-ticket $ARGUMENTS` first. Keep `jira_title`, `test_case_name`, `scope`, `acs_covered` and the step count.

## Step 2 — Check for an existing test case

```bash
python3 .claude/scripts/qa_testcase.py check $ARGUMENTS
```

If `linked_testcases` is not empty, ask with `AskUserQuestion` whether to **stop** (recommended; name the existing keys) or **create another one anyway**.

## Step 3 — Name

The name is always **"Verify " + the scenario Title**. Use the parsed `test_case_name` exactly. The script drops lead-ins like "End-to-end test for", keeps a Title that already starts with "Verify", and otherwise prefixes "Verify " (e.g. "End-to-end test for percentage coupons in the cart" → "Verify percentage coupons in the cart").

## Step 4 — Pick the cycle

```bash
python3 .claude/scripts/qa_testcase.py cycles
```

Choose the cycle whose feature area best matches the ticket (from the Jira title and the steps). Never pick one marked "Deprecated". Ask with `AskUserQuestion`: header "Cycle", your best match first labelled "(Recommended)", then the 2–3 next best. Put the proposed name in the question text so the user can correct it via "Other".

## Step 5 — Create

```bash
python3 .claude/scripts/qa_testcase.py create $ARGUMENTS --cycle <CYCLE-KEY>
```

Add `--name "<name>"` only if the user typed a different name in Step 4.

The script creates the test case (objective, preconditions, status To Do), writes all steps (Action → Test step, Expected Result → Expected result, inline `code` kept), links it to the Jira ticket, adds it to the cycle as "Not Executed", forces To Do if Zephyr ignored it, then re-reads everything and returns check flags.

If it fails partway, report what was created and the error. Don't retry blindly and don't delete anything.

## Output

1. `Created <KEY> — "<name>"`
2. This table, from the script's JSON:

| Field | Value |
|---|---|
| **Test case** | `<KEY>` |
| **Status** | To Do ✓ / ✗ (`status_is_todo`) |
| **Steps** | `<steps_saved>` of `<steps_expected>` |
| **Coverage** | Linked to $ARGUMENTS ✓ / ✗ |
| **Cycle** | `<cycle>` ✓ / ✗ (`in_cycle`) |

3. If any check failed or the step counts differ, one sentence saying which.
