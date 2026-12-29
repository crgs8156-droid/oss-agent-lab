import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase

from scripts import build_guides as bg


class GuideTests(TestCase):
    def setUp(self):
        self.row = dict(repo="org/project", status="ACTIVE", device_safe=True,
                        tier="tier_3_emerging", bucket="beginner_friendly_unknowns",
                        primary_language="Python", domain_tags=["cli", "testing"],
                        contributor_score=60, external_pr_merge_rate=0.75,
                        median_first_response_hours=13/3600, open_issues=3,
                        ai_policy="UNSPECIFIED", ai_pr_text_banned=False, has_agents_md=False,
                        contributor_rules=dict(requires_cla=False, requires_dco=False,
                                               requires_linked_issue=False, max_open_prs=None),
                        demo_pr_structure=dict(has_template=True, required_sections=["Summary"],
                                               checklist_items=["Tested"]),
                        security_score=None, ai_policy_source=None, ai_policy_evidence=None,
                        external_pr_count=4, responded_pr_count=2, low_sample=False,
                        gsoc_years=[], updated_at="2026-12-29", policy_scanned_at="2026-12-29")

    def test_feed_filters_and_sort(self):
        rows = [self.row, dict(self.row, repo="org/top", contributor_score=88),
                dict(self.row, ai_policy="BANNED"), dict(self.row, status="BLOCKED_SECURITY"),
                dict(self.row, device_safe=False), dict(self.row, contributor_score=59.99)]
        feed = bg.agent_feed(rows)
        self.assertEqual([r["repo"] for r in feed], ["org/top", "org/project"])
        self.assertEqual(feed[1]["open_beginner_issues"], 3)
        self.assertEqual(set(feed[1]), set(bg.FEED_KEYS) | {"open_beginner_issues", "guide_path"})

    def test_safe_paths(self):
        self.assertEqual(bg.guide_path("Org-x/lib_a.js"), "guides/Org-x__lib_a.js.md")
        for name in ("../evil", "org/..", "org/a/b", "/etc", "a/b\\c", "x/%2e"):
            with self.assertRaises(ValueError):
                bg.guide_path(name)

    def test_language_details(self):
        text = bg.language_sections([self.row, dict(self.row, primary_language="JavaScript"),
                                     dict(self.row, primary_language="TypeScript")])
        self.assertEqual(text.count("<details><summary>"), 6)
        self.assertEqual(text.count("</summary>\n\n| Repo"), 6)
        self.assertEqual(text.count("\n\n</details>"), 6)
        self.assertIn("TypeScript/JavaScript (2)", text)
        self.assertEqual(text.count("guides/org__project.md"), 3)

    def test_generated_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            rows = [self.row, dict(self.row, repo="org/ban", ai_policy="BANNED"),
                    dict(self.row, repo="org/block", status="BLOCKED_SECURITY")]
            (root / "data/orgs.json").write_text(json.dumps(rows))
            bg.build(root)
            self.assertEqual(len(list((root / "guides").glob("*.md"))), 2)
            feed = json.loads((root / "data/agent_feed.json").read_text())
            self.assertEqual([x["repo"] for x in feed], ["org/project"])
            guide = (root / feed[0]["guide_path"]).read_text()
            for value in ("- [ ] Tested", "13s", "Not indexed", "## Summary"):
                self.assertIn(value, guide)

    def test_inherited_source(self):
        row = dict(self.row, ai_policy_source="org/.github/AI_POLICY.md")
        self.assertIn("github.com/org/.github/blob/HEAD/AI_POLICY.md", bg.source_link(row))
