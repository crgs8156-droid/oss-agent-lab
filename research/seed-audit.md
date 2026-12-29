# Contributor seed audit · 2026-12-29 UTC

[137 seeds](../seeds.yaml) · [Evidence per repository](seed-evidence.csv) · [All 77 original decisions](original-audit.csv)

The original [screening snapshot](screening.csv) has 77 distinct entries. GitHub redirected facebook/react to react/react. The invalid docusaurus/docusaurus path was mapped to meta/docusaurus via facebook/docusaurus and excluded under the flagship cap. No duplicate or archived canonical targets surfaced. Of 62 original flagships, 27 fit the selection. All 11 eligible midsize originals remain. There are 99 additions.

| GitHub stars | Repositories | Share |
|---|---:|---:|
| Above 20,000 | 27 | 19.7% |
| 2,000 through 20,000 | 62 | 45.3% |
| 300 through 1,999 | 48 | 35.0% |

## How to pick a first contribution

Filter the evidence CSV for a published policy, a recent issue update, few comments and a small open PR count. Blank queue fields mean unmeasured. Read the thread and look for linked work first. For example, [pyscn #810](https://github.com/ludo-technologies/pyscn/issues/810) describes a remaining case after an earlier fix. Check whether a small regression test is still wanted. [StackQL #252](https://github.com/stackql/stackql/issues/252) already had a volunteer despite being unassigned.

Start with the [browser-only precautions](../OPERATIONS.md). A policy page was confirmed for 107 projects, including 31 emerging projects. Treat unverified rows as research leads and verify reporting channels before deeper work. No candidate code ran locally. Public evidence cannot guarantee device safety, test quality, low competition or acceptance.

## Selection rules and limits

- Used GitHub REST repository metadata for spelling, stars, primary language, archive status and license. Required a push within 30 days and evidence of outside merges. Used OSI license identifiers, with direct license checks for [CPython](https://github.com/python/cpython/blob/main/LICENSE), [Node](https://github.com/nodejs/node/blob/main/LICENSE) and [Sphinx](https://github.com/sphinx-doc/sphinx/blob/master/LICENSE.rst). A license review hold indicates uncertainty. Individual assets, bundled code and docs may have separate terms.
- Prioritized the flagship cap over retaining every active original. Selected for outside merges, language coverage and contributor opportunities. The 39 exclusions comprise 22 for fit or cap, 10 unresolved licenses, five content licenses, one public-domain mirror and one stale repository. No additional flagships were introduced.
- Searched GitHub by language and star range with good-first-issues or help-wanted-issues, recent pushes and organization ownership. Used up to 100 hits per query. Checked merged PRs among 20 closed PRs for user accounts with CONTRIBUTOR or NONE association and merges since November 29. Expanded Jupyter Notebook and IPython to 100 closed PRs without a date cutoff. Association is a proxy and cannot confirm first-time status. Samples reflect creation order and may miss more recent merges.
- All emerging projects had a default-branch commit in each of December 16–22 and December 23–29, fewer than 30 open PRs, a test-related source path and a successful default-branch workflow with test activity since December 22. Workflow scope varies from smoke or release tests to larger suites. No full-suite pass is implied. Queue size does not measure applicants per issue.
- Found unassigned, unlocked good first issue or help wanted leads for 115 projects, including all emerging entries. Only 79 had a selected lead updated since October 1. Recheck before claiming. The remaining 22 projects have sample merges but no matching lead in the checked pages.
- Bucket priority follows repeated direct mentoring organization matches, then single-year matches as speculative 2027 candidates, then midsize projects with five or more qualifying merges in the standard sample. The remaining beginner discovery pool uses outside acceptance as its baseline. Task difficulty varies. Years cover direct project or parent matches in Google's [2024](https://summerofcode.withgoogle.com/api/program/2024/organizations/), [2025](https://summerofcode.withgoogle.com/api/program/2025/organizations/) and [2026](https://summerofcode.withgoogle.com/api/program/2026/organizations/) directories. Broad umbrella membership alone was excluded. Empty lists mean no recorded match. Organization participation does not establish a specific repository had a slot. No 2027 acceptance is confirmed.
