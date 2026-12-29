from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import fetch_metrics as fm


def events(*nodes):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": False}}


class MetricsTests(TestCase):
    def setUp(self):
        self.repo = dict(stargazerCount=1, isArchived=False, licenseInfo={"spdxId": "MIT"},
                         pushedAt="2026-01-01T00:00:00Z", rootPolicy=None, githubPolicy=None,
                         pullRequests=events())
        self.data = dict(repository=self.repo, search={"issueCount": 0})
        self.now = datetime(2026, 4, 1, tzinfo=timezone.utc)

    def test_unknown_sample(self):
        def comment(login):
            return dict(author=dict(login=login), createdAt="2026-01-01T01:00:00Z")

        pr = dict(author=dict(login="dev"), state="MERGED", authorAssociation="NONE",
                  createdAt="2026-01-01T00:00:00Z",
                  comments=events(comment("DEV"), comment("renovate"), comment("auto[bot]"),
                                  dict(comment("auto"), author={"__typename": "Bot", "login": "auto"}),
                                  dict(comment("peer"), createdAt="2026-01-03T00:00:00Z")),
                  reviews=events(dict(author={"login": "peer"}, submittedAt="2026-01-02T00:00:00Z")))
        stats = fm.contributor_metrics([
            pr, dict(pr, authorAssociation="FIRST_TIME_CONTRIBUTOR", state="CLOSED", reviews=events()),
            dict(pr, authorAssociation="CONTRIBUTOR"), dict(pr, author={"login": "dependabot"})])
        self.assertEqual(stats["unknown_pr_count"], 2)
        self.assertEqual(stats["unknown_pr_merge_rate"], 0.5)
        self.assertEqual(stats["median_first_response_hours"], 36)

    def test_unindexed_and_empty(self):
        with patch.object(fm, "urlopen", side_effect=HTTPError("", 404, "", {}, None)):
            card = fm.scorecard("example/repo")
        row = fm.metrics({}, self.data, card, self.now)
        self.assertEqual(row["status"], "ACTIVE")
        self.assertEqual(row["scorecard_status"], "NOT_INDEXED")
        self.assertIsNone(row["security_score"])
        self.assertIsNone(row["unknown_pr_merge_rate"])
        self.assertTrue(row["low_sample"])
        self.assertEqual(row["response_speed"], "UNKNOWN")
        self.assertEqual(row["contributor_score"], 44.5)

    def test_gate(self):
        for change, risk, blocked in [
            ({}, {}, False), ({}, {"Binary-Artifacts": 4}, True),
            ({}, {"Dangerous-Workflow": 0}, True), ({"licenseInfo": None}, {}, True),
            ({"isArchived": True}, {}, True), ({"pushedAt": "2025-12-31T23:59:59Z"}, {}, True)
        ]:
            card = ("INDEXED", 1, {"Binary-Artifacts": 5, "Dangerous-Workflow": 1,
                                   "Token-Permissions": 0, "Maintained": 0, **risk})
            data = dict(self.data, repository=dict(self.repo, **change))
            self.assertEqual(fm.metrics({}, data, card, self.now)["device_safe"], not blocked)

    def test_resume_before_limit(self):
        import tempfile
        import json
        with tempfile.TemporaryDirectory() as folder:
            root = fm.Path(folder)
            (root / "seeds.yaml").write_text("- repo: org/first\n- repo: org/second\n")
            output = root / "orgs.json"
            output.write_text(json.dumps([dict(repo="org/first",
                                               updated_at=datetime.now(timezone.utc).isoformat())]))
            with (patch.object(fm, "ROOT", root), patch.object(fm, "OUTPUT", output),
                  patch.object(fm.sys, "argv", ["fetch", "--resume", "--limit", "1"]),
                  patch.object(fm, "token", return_value="mock"),
                  patch.object(fm, "github", return_value=dict(self.data, rateLimit={"remaining": 10})) as api,
                  patch.object(fm, "scorecard", return_value=("NOT_INDEXED", None, dict.fromkeys(fm.CHECKS))),
                  patch("builtins.print")):
                self.assertEqual(fm.main(), 0)
                api.assert_called_once_with("org/second", "mock")
            self.assertEqual(len(json.loads(output.read_text())), 2)
