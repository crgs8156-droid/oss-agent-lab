"""Collect one GitHub GraphQL response and one public Scorecard per seed."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/orgs.json"
OSI = set(Path(__file__).with_name("osi-licenses.txt").read_text().split())
CHECKS = ("Dangerous-Workflow", "Binary-Artifacts", "Token-Permissions", "Maintained")
QUERY = """
query Metrics($owner:String!, $name:String!, $issues:String!) {
  rateLimit { remaining resetAt }
  search(query:$issues, type:ISSUE) { issueCount }
  repository(owner:$owner, name:$name) {
    stargazerCount isArchived licenseInfo { spdxId } pushedAt
    rootPolicy: object(expression:"HEAD:SECURITY.md") { __typename }
    githubPolicy: object(expression:"HEAD:.github/SECURITY.md") { __typename }
    pullRequests(first:30, states:[MERGED,CLOSED],
                 orderBy:{field:UPDATED_AT,direction:DESC}) {
      nodes {
        state authorAssociation author { __typename login } createdAt mergedAt
        comments(first:100) {
          pageInfo { hasNextPage }
          nodes { author { __typename login } createdAt }
        }
        reviews(first:100) {
          pageInfo { hasNextPage }
          nodes { author { __typename login } submittedAt }
        }
      }
    }
  }
}
"""


def token():
    value = os.getenv("GITHUB_TOKEN", "").strip()
    if not value:
        try:
            value = subprocess.check_output(
                ["gh", "auth", "token"], text=True, timeout=10,
                stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.SubprocessError):
            pass
    if not value:
        raise SystemExit("Set GITHUB_TOKEN or authenticate with gh auth login.")
    return value


def github(repo, auth):
    owner, name = repo.split("/")
    variables = dict(owner=owner, name=name,
                     issues=f'repo:{repo} is:issue is:open label:"good first issue","help wanted"')
    request = Request("https://api.github.com/graphql",
                      json.dumps(dict(query=QUERY, variables=variables)).encode(),
                      {"Authorization": "Bearer " + auth, "Content-Type": "application/json"})
    with urlopen(request, timeout=60) as response:
        result = json.load(response)
    if result.get("errors"):
        raise ValueError("; ".join(e["message"] for e in result["errors"])[:400])
    data = result["data"]
    limit = data["rateLimit"]
    if limit["remaining"] < 100:
        print(f"GitHub rate limit warning: {limit}", file=sys.stderr)
    return data


def scorecard(repo):
    try:
        with urlopen("https://api.scorecard.dev/projects/github.com/" + repo,
                     timeout=10) as response:
            report = json.load(response)
    except HTTPError as exc:
        if exc.code != 404:
            raise
        return "NOT_INDEXED", None, dict.fromkeys(CHECKS)
    score = report["score"]
    if not 0 <= score <= 10:
        raise ValueError("Invalid Scorecard score")
    # Scorecard reserves -1 for checks without a result.
    values = {c["name"]: c["score"] for c in report["checks"]
              if c["name"] in CHECKS and c.get("score") in range(11)}
    return "INDEXED", score, {name: values.get(name) for name in CHECKS}


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


BOT_PATTERNS = ("[bot]", "-bot", "bot-", "cla-bot", "clabot", "claassistant",
                "easycla", "google-cla", "cla-checker", "linux-foundation-easycla", "codecov", "mergify", "bors",
                "dependabot", "renovate", "github-actions")


def human(item):
    if (item.get("author") or {}).get("__typename") == "Bot":
        return ""
    login = ((item.get("author") or {}).get("login") or "").lower()
    if login.endswith("[bot]") or login in {"dependabot", "renovate", "github-actions"}:
        return ""
    return login


def contributor_metrics(prs):
    count = merged = truncated = 0
    delays = []
    for pr in prs:
        author = human(pr)
        if not author or pr["authorAssociation"] in {"OWNER", "MEMBER", "COLLABORATOR"}:
            continue
        count += 1
        merged += pr["state"] == "MERGED"
        created = timestamp(pr["createdAt"])
        replies = []
        for kind, field in (("comments", "createdAt"), ("reviews", "submittedAt")):
            for event in pr[kind]["nodes"]:
                login = human(event)
                if not login or login == author or any(pattern in login for pattern in BOT_PATTERNS):
                    continue
                if event[field]:
                    replies.append(timestamp(event[field]))
        truncated += any(pr[k]["pageInfo"]["hasNextPage"] for k in ("comments", "reviews"))
        if replies:
            delays.append((min(replies) - created).total_seconds() / 3600)
    hours = statistics.median(delays) if delays else None
    return dict(external_pr_count=count, external_pr_merge_rate=merged/count if count else None,
                low_sample=count < 3, median_first_response_hours=hours,
                responded_pr_count=len(delays), truncated_pr_count=truncated)


def metrics(seed, data, card, now):
    repo = data["repository"]
    status, security, checks = card
    issues = data["search"]["issueCount"]
    stats = contributor_metrics(repo["pullRequests"]["nodes"])
    hours = stats["median_first_response_hours"]
    speed = ("UNKNOWN" if hours is None else "FAST_<24H" if hours < 24
             else "MODERATE_<72H" if hours < 72 else "SLOW")
    merge = 0.30 if stats["low_sample"] else stats["external_pr_merge_rate"]
    response = 0.5 if hours is None else 24 / (24 + hours)
    score = (40 * merge + 25 * response + 2 * (6 if status == "NOT_INDEXED" else security)
             + 15 * min(issues / 10, 1))
    binary = checks["Binary-Artifacts"]
    reasons = []
    if checks["Dangerous-Workflow"] == 0:
        reasons.append("Dangerous-Workflow")
    if binary is not None and binary < 5:
        reasons.append("Binary-Artifacts")
    if repo["isArchived"]:
        reasons.append("archived")
    if (repo["licenseInfo"] or {}).get("spdxId") not in OSI:
        reasons.append("no confirmed OSI license")
    if not repo["pushedAt"] or timestamp(repo["pushedAt"]) < now - timedelta(days=90):
        reasons.append("no push in 90 days")
    policy = any((repo[key] or {}).get("__typename") == "Blob"
                 for key in ("rootPolicy", "githubPolicy"))
    fields = {key: repo[key] for key in ("stargazerCount", "isArchived", "licenseInfo", "pushedAt")}
    return dict(seed, **fields, **stats, hasSecurityPolicy=policy, open_issues=issues,
                scorecard_status=status, security_score=security, scorecard_checks=checks,
                device_safe=not reasons, status="BLOCKED_SECURITY" if reasons else "ACTIVE",
                block_reasons=reasons, contributor_score=round(score, 2),
                response_speed=speed, updated_at=now.isoformat())


def save(rows):
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=OUTPUT.parent, delete=False) as out:
        json.dump(list(rows.values()), out, indent=2, allow_nan=False)
        out.write("\n")
    os.replace(out.name, OUTPUT)


def ranking_key(row):
    # Other score components can outweigh the conservative merge fallback.
    return row["external_pr_merge_rate"] is None, -row["contributor_score"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")
    seeds = yaml.safe_load((ROOT / "seeds.yaml").read_text())
    rows = {r["repo"]: r for r in json.loads(OUTPUT.read_text())} if OUTPUT.exists() else {}
    today = datetime.now(timezone.utc).date().isoformat()
    if args.resume:
        seeds = [s for s in seeds if not rows.get(s["repo"], {}).get("updated_at", "").startswith(today)]
    selected = seeds[:args.limit]
    auth = token() if selected else None
    results = []
    errors = 0
    for seed in selected:
        repo = seed["repo"]
        source = "GitHub"
        try:
            data = github(repo, auth)
            source = "Scorecard"
            card = scorecard(repo)
            source = "metrics"
            row = metrics(seed, data, card, datetime.now(timezone.utc))
        except (URLError, TimeoutError, ValueError, KeyError, TypeError) as exc:
            print(f"{repo} {source}: {exc}", file=sys.stderr)
            errors += 1
            if source == "GitHub" and (getattr(exc, "code", None) in {401, 403, 429}
                                       or "rate limit" in str(exc).lower()):
                break
            continue
        rows[repo] = row
        save(rows)
        results.append(row)
        if data["rateLimit"]["remaining"] == 0:
            break
    active = sum(r["device_safe"] for r in results)
    missing = sum(r["scorecard_status"] == "NOT_INDEXED" for r in results)
    print(f"Tested {len(results)+errors}/{len(selected)} | ACTIVE {active} | "
          f"BLOCKED_SECURITY {len(results)-active} | NOT_INDEXED {missing} | errors {errors}")
    print("repo                        score  external_pr_count  external_pr_merge_rate  median_first_response_hours  status")
    for r in sorted(results, key=ranking_key)[:5]:
        rate, hours = r["external_pr_merge_rate"], r["median_first_response_hours"]
        rate_text = "N/A" if rate is None else f"{rate:.1%}"
        hours_text = "N/A" if hours is None else f"{hours:.2f}"
        print(f"{r['repo']:<26} {r['contributor_score']:6.2f} {r['external_pr_count']:18} "
              f"{rate_text:>23} {hours_text:>28}  {r['status']}")
    return int(len(results) != len(selected))


if __name__ == "__main__":
    sys.exit(main())
