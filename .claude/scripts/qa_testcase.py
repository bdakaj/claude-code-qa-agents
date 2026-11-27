#!/usr/bin/env python3
"""Zephyr Essential helper for the /qa-testcase command.

Subcommands (all print JSON to stdout):
  parse  <TICKET>                          Parse the Test Scenario + Summary of qa-reports/<TICKET>.md
  check  <TICKET>                          List Zephyr test cases already linked to the Jira ticket
  cycles                                   List the cycles in the regression folder
  create <TICKET> [--name N] --cycle KEY   Create test case (To Do), add steps, link coverage, add to cycle
  add-to-cycle <TESTCASE> --cycle KEY      Add an existing test case to one more cycle (e.g. Smoke) as Not Executed
  cycle-size --cycle KEY                   Count the test executions in a cycle

Settings come from environment variables (see .claude/qa-config.example.md):
  ZEPHYR_TOKEN                  API token (required, never printed)
  QA_PROJECT_KEY                Jira/Zephyr project key, e.g. SHOP
  QA_REPORTS_DIR                Folder with the /qa-ticket reports
  ZEPHYR_REGRESSION_FOLDER_ID   Folder that holds the regression cycles
  ZEPHYR_STATUS_TODO_ID         Id of the "To Do" test case status
  ZEPHYR_BASE_URL               Optional, defaults to the US Zephyr Essential API
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile

def setting(name, default=None):
    value = os.environ.get(name, default)
    if value in (None, ""):
        sys.exit(f"{name} is not set (see .claude/qa-config.example.md)")
    return value


BASE = os.environ.get("ZEPHYR_BASE_URL", "https://prod-api.zephyr4jiracloud.com/v2")
PROJECT = os.environ.get("QA_PROJECT_KEY", "")
REPORTS = os.path.expanduser(os.environ.get("QA_REPORTS_DIR", "qa-reports"))


def token():
    return setting("ZEPHYR_TOKEN")


def regression_folder_id():
    return int(setting("ZEPHYR_REGRESSION_FOLDER_ID"))


def status_todo_id():
    return int(setting("ZEPHYR_STATUS_TODO_ID"))


def project():
    return PROJECT or setting("QA_PROJECT_KEY")


def api(method, path, body=None):
    # curl uses the system CA store, which some Python builds lack.
    # Headers go in on stdin so the token never appears in the process list.
    cmd = ["curl", "-s", "-w", "\n%{http_code}", "-X", method, "-H", "@-", BASE + path]
    tmp = None
    if body is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(body, tmp)
        tmp.close()
        cmd += ["--data-binary", "@" + tmp.name]
    headers = f"Authorization: Bearer {token()}\nContent-Type: application/json\n"
    try:
        res = subprocess.run(cmd, input=headers, capture_output=True, text=True)
    finally:
        if tmp:
            os.unlink(tmp.name)
    raw, _, code = res.stdout.rpartition("\n")
    if res.returncode != 0 or not code.startswith("2"):
        sys.exit(f"{method} {path} failed: HTTP {code} {raw[:500]} {res.stderr[:200]}")
    return json.loads(raw) if raw.strip() else {}


def split_row(line):
    # Split a markdown table row on pipes that are not inside `code` spans.
    cells, buf, in_code = [], "", False
    for ch in line.strip().strip("|"):
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(buf.strip())
            buf = ""
        else:
            buf += ch
    cells.append(buf.strip())
    return cells


def tables(section):
    rows, out = [], []
    for line in section.splitlines() + [""]:
        if line.strip().startswith("|"):
            if not re.match(r"^\|[\s:|-]+\|$", line.strip()):
                rows.append(split_row(line))
        elif rows:
            out.append(rows)
            rows = []
    return out


def section(text, title):
    # Reports may use ## or ### section headings; #### sub-headings stay inside the section.
    m = re.search(rf"^###? {re.escape(title)}\s*$(.*?)(?=^###? |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def kv(table):
    return {re.sub(r"\*", "", r[0]).strip(): r[1] for r in table[1:] if len(r) >= 2}


def to_html(s):
    # Markdown cell -> Zephyr rich text: escape, then `code` -> <code>, **b** -> <b>.
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\((?:see )?Open Question (\d+)\)", r"(Open Question \1 in QA report)", s)
    s = re.sub(r"see Open Question (\d+)(?! in QA report)", r"see Open Question \1 in QA report", s)
    return s.replace("<br>", "<br />")


def test_case_name(title):
    # "Verify " + the Test Scenario Title, minus the "End-to-end test for" style lead-in.
    s = re.sub(r"[*`]", "", title).strip().rstrip(".")
    if re.match(r"verify\b", s, re.I):
        return "Verify" + s[6:]
    s = re.sub(
        r"^end-to-end\s+(?:(?:smoke\s+)?(?:test|verification|validation|regression)\s+(?:for|of)\s+"
        r"|verification\s+(?=that\s))?",
        "", s, flags=re.I,
    )
    s = re.sub(r"\s+end-to-end$", "", s, flags=re.I)
    return f"Verify {s}"


def parse(ticket):
    path = f"{REPORTS}/{ticket}.md"
    if not os.path.exists(path):
        sys.exit(f"Report not found: {path} — run /qa-ticket {ticket} first")
    text = open(path).read()
    scen = tables(section(text, "Test Scenario"))
    if len(scen) < 2:
        sys.exit(f"Test Scenario section in {path} is missing its header or steps table")
    # Older reports put the scenario header in one horizontal row (Scenario ID | Title | ...).
    cols = [re.sub(r"\*", "", c).strip() for c in scen[0][0]]
    header = dict(zip(cols, scen[0][1])) if "Title" in cols and len(scen[0]) > 1 else kv(scen[0])
    steps = [
        {"step": r[0], "action": r[1], "expected": r[2]}
        for r in scen[1][1:]
        if len(r) >= 3 and r[0].strip().isdigit()
    ]
    summary = kv(tables(section(text, "Summary"))[0]) if tables(section(text, "Summary")) else {}
    if not steps:
        sys.exit("No steps found in the Test Scenario steps table")
    if not header.get("Title", "").strip():
        sys.exit(f"Test Scenario in {path} has no Title row to name the test case from")
    return {
        "ticket": ticket,
        "report": path,
        "jira_title": summary.get("Title", ""),
        "scope": summary.get("Scope", ""),
        "scenario_title": header.get("Title", ""),
        "test_case_name": test_case_name(header.get("Title", "")),
        "preconditions": header.get("Preconditions", ""),
        "acs_covered": header.get("ACs Covered", ""),
        "steps": steps,
    }


def jira_issue_id(ticket):
    raw = subprocess.run(["jira", "issue", "view", ticket, "--raw"], capture_output=True, text=True)
    if raw.returncode != 0:
        sys.exit(f"jira issue view {ticket} failed: {raw.stderr.strip()[:300]}")
    return int(json.loads(raw.stdout)["id"])


def linked(ticket):
    return [t["key"] for t in api("GET", f"/issuelinks/{ticket}/testcases")]


def cycles():
    data = api("GET", f"/testcycles?projectKey={project()}&folderId={regression_folder_id()}&maxResults=200")
    return [{"key": c["key"], "name": c["name"]} for c in data.get("values", [])]


def create(ticket, name, cycle):
    p = parse(ticket)
    name = name or p["test_case_name"]
    issue_id = jira_issue_id(ticket)
    scope = f" ({p['scope']})" if p["scope"] else ""
    acs = f" Covers ACs {p['acs_covered']} from QA report {ticket}." if p["acs_covered"] else ""
    precondition = re.sub(r"\.\s+(?=[A-Z(])", ".<br />", to_html(p["preconditions"]))

    tc = api("POST", "/testcases", {
        "projectKey": project(),
        "name": name,
        "objective": f"End-to-end test for {ticket}: {html.escape(p['jira_title'], quote=False)}{scope}.{acs}",
        "precondition": precondition,
        "statusName": "To Do",
    })
    key = tc["key"]

    api("POST", f"/testcases/{key}/teststeps", {
        "mode": "OVERWRITE",
        "items": [{"inline": {"description": to_html(s["action"]), "expectedResult": to_html(s["expected"])}}
                  for s in p["steps"]],
    })
    api("POST", f"/testcases/{key}/links/issues", {"issueId": issue_id})
    execution = api("POST", "/testexecutions", {
        "projectKey": project(), "testCaseKey": key, "testCycleKey": cycle, "statusName": "Not Executed",
    })

    # Enforce To Do even if the create call ignored statusName.
    current = api("GET", f"/testcases/{key}")
    if current["status"]["id"] != status_todo_id():
        current["status"] = {"id": status_todo_id()}
        api("PUT", f"/testcases/{key}", current)
        current = api("GET", f"/testcases/{key}")

    step_total = api("GET", f"/testcases/{key}/teststeps?maxResults=100").get("total")
    in_cycle = api("GET", f"/testexecutions?projectKey={project()}&testCycle={cycle}&testCase={key}").get("total")
    return {
        "key": key,
        "name": name,
        "status_is_todo": current["status"]["id"] == status_todo_id(),
        "steps_expected": len(p["steps"]),
        "steps_saved": step_total,
        "coverage_linked": key in linked(ticket),
        "cycle": cycle,
        "execution_id": execution.get("id"),
        "in_cycle": bool(in_cycle),
    }


def add_to_cycle(testcase, cycle):
    existing = api("GET", f"/testexecutions?projectKey={project()}&testCycle={cycle}&testCase={testcase}").get("total")
    if not existing:
        api("POST", "/testexecutions", {
            "projectKey": project(), "testCaseKey": testcase, "testCycleKey": cycle, "statusName": "Not Executed",
        })
    return {"key": testcase, "cycle": cycle, "already_in_cycle": bool(existing), "size": cycle_size(cycle)}


def cycle_size(cycle):
    return api("GET", f"/testexecutions?projectKey={project()}&testCycle={cycle}&maxResults=1").get("total", 0)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("parse", "check"):
        sub.add_parser(c).add_argument("ticket")
    sub.add_parser("cycles")
    cr = sub.add_parser("create")
    cr.add_argument("ticket")
    cr.add_argument("--name", help="defaults to the parsed test_case_name")
    cr.add_argument("--cycle", required=True)
    ad = sub.add_parser("add-to-cycle")
    ad.add_argument("testcase")
    ad.add_argument("--cycle", required=True)
    sub.add_parser("cycle-size").add_argument("--cycle", required=True)
    a = ap.parse_args()

    if a.cmd == "parse":
        out = parse(a.ticket)
    elif a.cmd == "check":
        out = {"ticket": a.ticket, "linked_testcases": linked(a.ticket)}
    elif a.cmd == "cycles":
        out = cycles()
    elif a.cmd == "add-to-cycle":
        out = add_to_cycle(a.testcase, a.cycle)
    elif a.cmd == "cycle-size":
        out = {"cycle": a.cycle, "size": cycle_size(a.cycle)}
    else:
        out = create(a.ticket, a.name, a.cycle)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
