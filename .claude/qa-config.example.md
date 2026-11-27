# QA Agents — Project Settings

Copy this file to `.claude/qa-config.md` and fill in your values. Every QA command reads it first and uses these values wherever it says `{NAME}`.

The values below are for the fictional **Acme Shop** project used in `examples/`.

## Workspace and repositories

| Name | Value | Notes |
|---|---|---|
| `WORKSPACE` | `/Users/you/acme-shop` | Folder Claude Code runs in. Holds the repos, `.claude/` and the reports folder. |
| `FRONTEND_REPO` | `{WORKSPACE}/storefront` | Web UI repository |
| `BACKEND_REPO` | `{WORKSPACE}/shop-api` | API repository |
| `MAIN_BRANCH` | `main` | Default branch in both repos. The agents only read `origin/{MAIN_BRANCH}`. |
| `REPORTS_DIR` | `{WORKSPACE}/qa-reports` | Where reports are written. Scratch files go in `{REPORTS_DIR}/.work/`. |

## Frontend layout (optional parity check)

Use this when a new UI is being built next to a legacy one and both must behave the same. Leave `LEGACY_UI_PATH` empty if you have a single UI; the agents then skip every parity section.

| Name | Value | Notes |
|---|---|---|
| `NEW_UI_PATH` | `apps/web` | Path inside `FRONTEND_REPO` |
| `LEGACY_UI_PATH` | `legacy/` | Path inside `FRONTEND_REPO`, or empty |
| `PARITY_SCOPE` | Cart and Checkout pages | Which features exist in both UIs. Everything else is legacy-only and out of scope for parity. |
| `REALTIME_PATHS` | `apps/web/src/realtime/` (websocket handlers) | Where live events update client state. Checked as part of every data path. |

## Jira

| Name | Value | Notes |
|---|---|---|
| `JIRA_SITE` | `https://your-company.atlassian.net` | Used for links in reports |
| `PROJECT_KEY` | `SHOP` | Ticket keys look like `SHOP-1234` |

The agents use the [`jira` CLI](https://github.com/ankitpokhrel/jira-cli), read-only.

## Release branches and feature flags

| Name | Value | Notes |
|---|---|---|
| `RELEASE_BRANCH_PATTERN` | `release/YYYY.NN` (e.g. `release/2026.14`) | Main release branches |
| `HOTFIX_BRANCH_PATTERN` | main release + `.NN` (e.g. `release/2026.14.01`) | Part of that release's production set |
| `FLAG_REGISTRY_PATHS` | FE: `apps/web/src/config/feature-flags.ts` · BE: `shop/settings/flags.py` | Files that define feature flags and their defaults |

## E2E framework (for /at-generator)

| Name | Value | Notes |
|---|---|---|
| `E2E_FRAMEWORK` | `{WORKSPACE}/e2e` | Standalone Playwright + TypeScript framework |
| `E2E_RUN` | `pnpm --dir {E2E_FRAMEWORK} test` | Command to run tests |
| `E2E_BASE_URL` | `https://staging.acme-shop.example/` | Test environment for the new UI |
| `E2E_LEGACY_URL` | `https://staging.acme-shop.example/legacy/` | Test environment for the legacy UI (if any) |
| `E2E_SPEC_SUFFIX` | `.e2e.spec.ts` | Only files with this suffix are picked up by the config |
| `E2E_TEMPLATES` | `tests/cart/SHOP-104-percentage-coupon.e2e.spec.ts` | 1–3 existing specs that show the house style |

## Zephyr Essential (for /qa-testcase)

The helper script reads these from environment variables:

| Variable | Example | Notes |
|---|---|---|
| `ZEPHYR_TOKEN` | — | API token (Jira → Personal settings → Apps → Zephyr). Never commit it. |
| `QA_PROJECT_KEY` | `SHOP` | Same as `PROJECT_KEY` |
| `QA_REPORTS_DIR` | `/Users/you/acme-shop/qa-reports` | Same as `REPORTS_DIR` |
| `ZEPHYR_REGRESSION_FOLDER_ID` | `12345678` | Folder that holds your regression cycles |
| `ZEPHYR_STATUS_TODO_ID` | `1234567` | Id of the "To Do" test case status in your project |
| `ZEPHYR_BASE_URL` | `https://prod-api.zephyr4jiracloud.com/v2` | Change for EU instances |
