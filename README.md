# Claude Code QA Agents

Five [Claude Code](https://docs.claude.com/en/docs/claude-code) commands that do the heavy lifting of a QA engineer's day: analyze a ticket against the real code, inspect what was merged, compare two releases before go/no-go, turn the test scenario into a Zephyr test case, and turn it into a passing Playwright test.

> **Portfolio project.** I built these commands and use them every day on a client project (React/TypeScript front end, Python/Django back end, Jira, Zephyr, Playwright). This repo holds cleaned-up, project-independent versions: every client name, URL and id is replaced by settings in one config file. The `examples/` folder shows real output shapes for a fictional "Acme Shop".

## The commands

| Command | Input | What it does | Output |
|---|---|---|---|
| `/qa-ticket SHOP-104` | Jira ticket | Finds every commit for the ticket in the frontend and backend repos, traces the change end to end (API → store → filters → screen), checks each acceptance criterion against the code, and reports **only bugs it verified in code**. Ends with one ready-to-run test scenario. | [`examples/qa-reports/SHOP-104.md`](examples/qa-reports/SHOP-104.md) |
| `/qa-inspector` | — (or a date range) | Reviews everything merged since the last run in both repos, maps cross-repo impact and feature flags, ranks regression risk, and suggests manual tests. | `qa-inspector-<date>.md` |
| `/release-compare` | Two release branches | Cherry-pick-aware diff of two releases: what is genuinely new, what production has that the new release is **missing**, whether every ticket in the Jira fixVersion has its code on the branch, feature flag changes, verified risks, and a QA sweep checklist for the go/no-go. | `RELEASE-COMPARISON-<old>-vs-<new>.md` |
| `/qa-testcase SHOP-104` | A `/qa-ticket` report | Turns the report's test scenario into a Zephyr Essential test case (status To Do), links it to the ticket, suggests the right regression cycle and verifies everything was saved. | Zephyr test case |
| `/at-generator SHOP-104` | A `/qa-ticket` report | Writes a Playwright + TypeScript test for the scenario, runs it headed against the test environment, and debugs it until every step passes, without touching application code. | [`examples/e2e/SHOP-104-percentage-coupon.e2e.spec.ts`](examples/e2e/SHOP-104-percentage-coupon.e2e.spec.ts) |

## How a ticket flows through them

```mermaid
flowchart LR
    J[Jira ticket<br/>Ready for Testing] --> T["/qa-ticket"]
    G[(Frontend + backend<br/>repos, origin/main)] --> T
    T --> R[QA report<br/>verified bugs + test scenario]
    R --> C["/qa-testcase"] --> Z[Zephyr test case<br/>in a regression cycle]
    R --> A["/at-generator"] --> P[Passing Playwright test]
    B[(Release branches<br/>+ Jira fixVersion)] --> RC["/release-compare"] --> GO[Go / No-Go checklist]
```

## Design choices

- **Verified findings only.** A bug goes in the report only after the agent confirmed it by reading the code on `origin/main`. Everything plausible but unproven goes to *Open Questions* and is not counted. "No bugs found" is an expected, good outcome.
- **Trace to the screen, not just the diff.** A correct backend fix that the frontend still hides is reported as not fixed. The agent follows the data through fetch, store, client-side filters, live events and render.
- **Two-tier models to keep cost down.** A cheaper model (Sonnet) gathers commits, diffs and callers into a bundle file; a stronger model (Opus) reads the bundle, verifies hypotheses with read-only git commands and writes the report. The orchestrator passes no hints of its own, so the analysis isn't biased.
- **Read-only and prompt-free.** The agents only fetch and read `origin/...` refs, never check out or modify working trees, never run tests, and use simple one-command calls so a run never stalls on a permission prompt.
- **Release comparison that doesn't cry wolf.** Squash-merged cherry-pick bundles are the classic false positive ("this fix is missing from the release!"). The command confirms presence by patch-id and by file content before calling anything missing.
- **Legacy/new UI parity (optional).** When a new UI is built next to a legacy one, the agents compare user-visible behavior and treat unintended differences as bugs.
- **Real data in E2E tests.** The generator uses real test-environment records and only mocks error or edge conditions, so tests prove the feature works, not the mocks.

## Setup

1. Copy `.claude/` into the folder you run Claude Code in (the one that holds your repos).
2. Copy `.claude/qa-config.example.md` to `.claude/qa-config.md` and fill in your repos, branches, Jira site, paths and E2E settings. Leave `LEGACY_UI_PATH` empty if you have one UI.
3. Install and log in to the [`jira` CLI](https://github.com/ankitpokhrel/jira-cli) (read-only use).
4. For `/qa-testcase`: set `ZEPHYR_TOKEN`, `QA_PROJECT_KEY`, `QA_REPORTS_DIR`, `ZEPHYR_REGRESSION_FOLDER_ID` and `ZEPHYR_STATUS_TODO_ID` (see the config file).
5. For `/at-generator`: a Playwright + TypeScript framework with an authenticated fixture and a few existing specs as templates.

Then run `/qa-ticket <KEY>` in Claude Code.

```bash
# Check the helper script against the example report
QA_REPORTS_DIR=examples/qa-reports python3 .claude/scripts/qa_testcase.py parse SHOP-104
```

## Related

- [QA AI-assisted Dashboard](https://github.com/bdakaj/qa-ai-assisted-dashboard): a local web UI that runs these commands, shows the Jira queue and keeps every report searchable.

## License

MIT
