import json
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import scan_policies as scan


class PolicyTests(TestCase):
    def test_ban_wins_across_files(self):
        for phrase in ("No AI-generated code", "LLM contributions are not accepted",
                       "Do not submit AI-generated PRs"):
            result = scan.analyze({"AGENTS.md": "# Guidelines", "AI_POLICY.md": "Disclose AI.",
                                   ".github/CONTRIBUTING.md": phrase + ". More text."})
            self.assertEqual(result["ai_policy"], "BANNED")
            self.assertEqual(result["ai_policy_source"], ".github/CONTRIBUTING.md")
            self.assertEqual(result["ai_policy_evidence"], phrase + ".")

    def test_disclosure(self):
        for phrase in ("Please disclose AI usage", "You must declare any LLM use",
                       "Add an Assisted-by trailer", "Generated-by: Copilot", "Created with: Claude"):
            result = scan.analyze({"CLAUDE.md": "Tips", "CONTRIBUTING.md": phrase})
            self.assertEqual(result["ai_policy"], "DISCLOSURE_REQUIRED")
            self.assertEqual(result["ai_policy_source"], "CONTRIBUTING.md")

    def test_allowed(self):
        for path in scan.POLICY_PATHS:
            with self.subTest(path=path):
                result = scan.analyze({path: "We welcome AI tools. Disclosure is optional."})
                self.assertEqual(result["ai_policy"], "ALLOWED")
                self.assertFalse(result["has_agents_md"])

    def test_agent_docs_are_not_permission(self):
        for path in ("AGENTS.md", "CLAUDE.md"):
            result = scan.analyze({path: "Run tests before submitting."})
            self.assertTrue(result["has_agents_md"])
            self.assertEqual(result["ai_policy"], "UNSPECIFIED")

    def test_review_and_disclosure(self):
        for text in ("AI-assisted changes must be understood", "You must review AI-generated code",
                     "AI is allowed if you take responsibility for it"):
            with self.subTest(text=text):
                docs = {"CONTRIBUTING.md": text}
                self.assertEqual(scan.analyze(docs)["ai_policy"], "HUMAN_REVIEW_ONLY")
                docs["AI_USAGE_POLICY.md"] = "You must disclose your use of AI."
                self.assertEqual(scan.analyze(docs)["ai_policy"], "DISCLOSURE_REQUIRED")

    def test_restrictions_and_independent_prose_flag(self):
        for text in ("No AI-written PR descriptions", "Issues must be human-written",
                     "AI is allowed for code but not for PR descriptions",
                     "Review replies must be written by a human", "Do not use AI for comments"):
            with self.subTest(text=text):
                docs = {"CONTRIBUTING.md": text, "AI_POLICY.md": "Disclose AI usage."}
                result = scan.analyze(docs)
                self.assertTrue(result["ai_pr_text_banned"])
                self.assertEqual(result["ai_policy"], "RESTRICTED")
                docs["LLM_POLICY.md"] = "No AI-generated code."
                result = scan.analyze(docs)
                self.assertEqual(result["ai_policy"], "BANNED")
                self.assertTrue(result["ai_pr_text_banned"])
        result = scan.analyze({"AI_POLICY.md": "AI is allowed only on pre-approved issues."})
        self.assertFalse(result["ai_pr_text_banned"])
        self.assertEqual(result["ai_policy"], "RESTRICTED")

    def test_org_fallback_cache(self):
        cache = {}
        local = {"AGENTS.md": "# Build", scan.TEMPLATES[0]: "## Tests"}
        org = {"CONTRIBUTING.ai.md": "No AI-generated code. CLA required."}
        with patch.object(scan, "fetch_docs", side_effect=[local, org, {}, {"AI_POLICY.md": "AI allowed"}]) as api:
            first = scan.scan_repo("Example/one", "token", cache)
            second = scan.scan_repo("example/two", "token", cache)
            third = scan.scan_repo("Example/three", "token", cache)
            self.assertEqual([c.args[0] for c in api.call_args_list],
                             ["Example/one", "Example/.github", "example/two", "Example/three"])
        self.assertEqual(first["ai_policy_source"], "Example/.github/CONTRIBUTING.ai.md")
        self.assertTrue(first["demo_pr_structure"]["has_template"])
        self.assertTrue(first["has_agents_md"])
        self.assertFalse(first["contributor_rules"]["requires_cla"])
        self.assertEqual(second["ai_policy"], "BANNED")
        self.assertFalse(second["has_agents_md"])
        self.assertEqual(third["ai_policy"], "ALLOWED")

    def test_missing_org_is_cached(self):
        missing = {"errors": [{"type": "NOT_FOUND", "path": ["repository"]}]}
        with patch.object(scan, "urlopen", return_value=BytesIO(json.dumps(missing).encode())) as api:
            self.assertEqual(scan.fetch_docs("a/.github", "mock"), {})
            query = json.loads(api.call_args.args[0].data)["query"]
            self.assertEqual(query.count("object(expression:"), 3)
        cache = {}
        with patch.object(scan, "fetch_docs", return_value={}) as api:
            for repo in ("a/b", "a/c"):
                self.assertEqual(scan.scan_repo(repo, "token", cache)["ai_policy"], "UNSPECIFIED")
            self.assertEqual(api.call_count, 3)

    def test_unspecified_and_comments(self):
        result = scan.analyze({"AI_POLICY.md": "Generated by hand. <!-- No AI-generated\n"
                               "code. CLA DCO -->", "AGENTS.md": "<!-- hidden -->"})
        self.assertEqual(result["ai_policy"], "UNSPECIFIED")
        self.assertIsNone(result["ai_policy_source"])
        self.assertIsNone(result["ai_policy_evidence"])
        self.assertFalse(any(result["contributor_rules"].values()))
        self.assertEqual(result["demo_pr_structure"]["required_sections"], scan.FALLBACK)
        self.assertFalse(result["demo_pr_structure"]["has_template"])

    def test_rules_and_template_limits(self):
        raw = {"CONTRIBUTING.md": "Contributor License Agreement. git commit -s. "
               "Open an issue first. Maximum 3 open PRs. Disclose AI " + "a" * 500,
               scan.TEMPLATES[1]: "<!-- ## Hidden\n- [ ] hidden -->\n## Summary\n"
               "**Related Issue:**\n### Testing\n" + "- [ ] Verify\n" * 10}
        result = scan.analyze(raw)
        self.assertEqual(len(result["ai_policy_evidence"]), 200)
        self.assertEqual(result["contributor_rules"], dict(requires_cla=True, requires_dco=True,
                                                           max_open_prs=3, requires_linked_issue=True))
        self.assertEqual(result["demo_pr_structure"], dict(has_template=True,
                         required_sections=["Summary", "Related Issue", "Testing"],
                         checklist_items=["Verify"] * 8))

    def test_single_query(self):
        files = {f"d{i}": None for i in range(len(scan.PATHS))}
        files["d0"] = dict(text="AI is allowed.", isTruncated=False)
        payload = dict(data=dict(repository=files, rateLimit=dict(remaining=200)))
        with patch.object(scan, "urlopen", return_value=BytesIO(json.dumps(payload).encode())) as api:
            self.assertEqual(scan.fetch_docs("a/b", "mock"), {"AI_POLICY.md": "AI is allowed."})
            api.assert_called_once()
            query = json.loads(api.call_args.args[0].data)["query"]
            for path in scan.PATHS:
                self.assertIn(f'HEAD:{path}"', query)

    def test_resume_and_limit(self):
        rows = [dict(repo="a/b", status="BLOCKED_SECURITY"),
                dict(repo="a/c", status="ACTIVE", policy_scanned_at=datetime.now(timezone.utc).isoformat()),
                dict(repo="a/d", status="ACTIVE"), dict(repo="a/e", status="ACTIVE")]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "orgs.json"
            path.write_text(json.dumps(rows))
            with (patch.object(scan.metrics, "OUTPUT", path),
                  patch.object(scan.metrics, "token", return_value="mock"),
                  patch.object(scan.sys, "argv", ["scan", "--resume", "--limit", "1"]),
                  patch.object(scan, "fetch_docs", return_value={"AI_POLICY.md": "AI is allowed"}) as fetch,
                  patch("builtins.print")):
                self.assertEqual(scan.main(), 0)
                fetch.assert_called_once_with("a/d", "mock")
            saved = json.loads(path.read_text())
            self.assertIn("policy_scanned_at", saved[2])
            self.assertEqual(saved[:2] + saved[3:], rows[:2] + rows[3:])

    def test_permission_and_conditional_language(self):
        for text, expected in [
            ("AI is permitted. You must personally review every change.", "HUMAN_REVIEW_ONLY"),
            ("Code generated by AI must be reviewed by a human.", "HUMAN_REVIEW_ONLY"),
            ("AI tools are allowed. You must declare their use.", "DISCLOSURE_REQUIRED"),
            ("AI is not allowed except on approved issues.", "RESTRICTED"),
            ("No AI policy has been established.", "UNSPECIFIED"),
            ("AI coding is permitted without disclosure.", "ALLOWED"),
        ]:
            with self.subTest(text=text):
                result = scan.analyze({"CONTRIBUTING.md": text})
                self.assertEqual(result["ai_policy"], expected)
                self.assertFalse(result["ai_pr_text_banned"])

    def test_ban_false_positives(self):
        for text in ("We have not (yet) banned AI contributions.",
                     "Do not use LLM output as an excuse for bad code.",
                     "We do not strictly forbid the use of AI.",
                     "A duplicate AI submission can lead to a temporary ban.",
                     "Read this article on another project's AI ban.",
                     "Preserve existing human-written comments.",
                     "We recommend an Assisted-by: trailer.",
                     "No AI used."):
            with self.subTest(text=text):
                self.assertEqual(scan.analyze({"CONTRIBUTING.md": text})["ai_policy"], "UNSPECIFIED")

    def test_limited_prohibitions(self):
        for text in ("No AI-generated sensitive content.",
                     "AI is banned on good first issues.",
                     "AI-written code with no pre-arranged reviewer will be closed."):
            with self.subTest(text=text):
                self.assertEqual(scan.analyze({"CONTRIBUTING.md": text})["ai_policy"], "RESTRICTED")
        agent = scan.analyze({"AGENTS.md": "Never draft PR descriptions or public comments."})
        self.assertTrue(agent["ai_pr_text_banned"])
        self.assertEqual(agent["ai_policy"], "RESTRICTED")

    def test_bans_distinguish_code_from_communication(self):
        for text, label in [
            ("Do not write comments about mundane refactorings.", "UNSPECIFIED"),
            ("Do not write a comment that restates the code.", "UNSPECIFIED"),
            ("Do not write a bare issue number in a commit message.", "UNSPECIFIED"),
            ("You must not use AI to speak for you.", "RESTRICTED"),
            ("If you cannot explain your AI-assisted code, the PR will be closed.", "HUMAN_REVIEW_ONLY"),
        ]:
            with self.subTest(text=text):
                result = scan.analyze({"AGENTS.md": text})
                self.assertEqual(result["ai_policy"], label)
                self.assertEqual(result["ai_pr_text_banned"], label == "RESTRICTED")
