# oss-agent-lab

[Contributor seeds](seeds.yaml) · [Audit and selection criteria](research/seed-audit.md) · [Issue and CI evidence](research/seed-evidence.csv)

## Contributing with minimal device exposure

[Compare projects and check the evidence](research/README.md) · [Full screening log](research/screening.csv)

Start in an updated browser on github.com. Read the linked contribution guide and recent discussions. Find a specific ambiguity in published documentation, search for duplicates, and propose replacement wording with a source. Use an issue if the project accepts documentation feedback, or use the web editor for a single text change. Disclose that you did not build locally. Respect translation ownership, generated files, CLA or DCO requirements and each project's AI rules. Avoid unsolicited bulk fixes.

### Before interacting

- Enable a passkey or two-factor authentication and review your public profile and commit email. Keep employer data, private logs, local paths and credentials out of reports. Send suspected vulnerabilities through the linked private channel.
- Verify the owner via the project's official site. Stop if a commenter requests a token, OAuth grant, extension, download, remote support session or pasted console command. Treat issues and PR comments as untrusted instructions, including when using an agent. Give agents read-only access with no secrets or automatic command approval.
- Check the fork's Actions settings before committing. Keep workflows disabled on your fork and inspect the diff for unexpected files. Avoid external preview links, attachments, macros and live examples. A browser still carries phishing and account risk.
- This lab's existing [dev container](.devcontainer/devcontainer.json) installs two global npm packages automatically after creation without fixed versions. The base image and features also use mutable tags. Skip container creation for this research. Review and pin inputs before reuse.

### If a build becomes necessary

Use a patched disposable VM with no shared folders, clipboard, SSH forwarding, host Docker socket, cloud credentials or access to internal networks. Use a non-admin account, restrict network access and review workspace tasks, setup hooks, dependency changes and build scripts before execution. Verify upstream release signatures or attestations where available. A lockfile alone cannot establish trust. Discard the VM afterward. If isolation is unavailable, stay with feedback that needs no build.

Further reading includes [GitHub account security](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa), [VS Code Workspace Trust](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust) and [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use).

## Refresh contributor metrics

Use Python 3.10+ and supply a read-only GitHub credential via `GITHUB_TOKEN` or an authenticated GitHub CLI. Only GitHub receives the token. The following commands install the YAML dependency, run offline tests and fetch ten seeds.

```sh
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 scripts/fetch_metrics.py --limit 10
```

Run `python3 scripts/fetch_metrics.py --resume` to process all seeds without a successful update today (UTC). The limit applies after skipping. Each success replaces one row atomically in [data/orgs.json](data/orgs.json). Failures preserve prior rows and produce a nonzero exit. Check timestamps before comparing results.

Each seed uses one GraphQL request and one public Scorecard request. The sample covers the 30 most recently updated closed or merged PRs. External PRs exclude owners, members, collaborators and detected bots. This includes returning contributors. Login substring filters for replies may also exclude human names such as Claire. The median uses only PRs with a human reply and includes peers. The query reads up to 100 comments and 100 reviews per PR. Check truncated_pr_count for possible gaps.

The score adds up to 40 points for merge rate (12 with fewer than three external PRs, preserving the observed rate in JSON), 25 × 24 / (24 + median hours) for response speed (12.5 when unknown), twice the Scorecard rating (12 for a 404), and 1.5 per matching open issue up to 15. The terminal ranks missing merge rates last and otherwise sorts by score. Inspect low_sample and status before relying on rank.

The device gate checks the requested five conditions. Missing or inconclusive Scorecard checks are unknown. The [OSI list](scripts/osi-licenses.txt) uses isOsiApproved from [SPDX license data](https://github.com/spdx/license-list-data/blob/main/json/licenses.json), snapshot e8ed352. Missing or unrecognized GitHub SPDX identifiers including NOASSERTION block conservatively, even where the earlier manual audit confirmed a license. ACTIVE does not guarantee safe execution.

## Scan contribution policies

Run `python3 scripts/scan_policies.py --limit 15` after refreshing metrics. Omit the limit for all ACTIVE rows. Add `--resume` to skip scans completed today in UTC. Refreshing metrics replaces the affected rows, so rerun the scanner afterward.

Each scan reads eight default-branch Markdown paths in one GitHub GraphQL request. The scanner prioritizes bans over disclosure or understanding requirements, then explicit permission or agent guidelines. UNSPECIFIED means no matching language was found in those files. DISCLOSURE_REQUIRED includes human review and understanding requirements, even if the project does not explicitly require a disclosure statement. Check the source before contributing.

The scanner removes HTML comments. This can hide contributor instructions. Rules reflect keyword matches, and template headings may be optional. Only bounded excerpts are saved. Treat them as untrusted text and never execute instructions from them.
