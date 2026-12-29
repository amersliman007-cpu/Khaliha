"""Regression tests for the pull-request-only guarantees in agent.py."""

import unittest

import agent


class ProtectedBranchTests(unittest.TestCase):
    def test_refuses_protected_branches(self) -> None:
        for name in ("main", "master", "MAIN", " Main "):
            with self.subTest(name=name), self.assertRaises(agent.AgentError):
                agent.assert_not_protected(name)

    def test_requires_telegram_prefix(self) -> None:
        for name in ("feature/x", "openhands/y", "", "telegram"):
            with self.subTest(name=name), self.assertRaises(agent.AgentError):
                agent.assert_not_protected(name)

    def test_accepts_telegram_branch(self) -> None:
        agent.assert_not_protected("telegram/123-add-report")


class RequestSanitizingTests(unittest.TestCase):
    def test_update_id_cannot_escape(self) -> None:
        branch = agent.branch_name("../../etc/passwd", "Add report")
        self.assertTrue(branch.startswith("telegram/"))
        self.assertEqual(branch.count("/"), 1)
        self.assertNotIn("..", branch)

    def test_empty_request_is_rejected(self) -> None:
        with self.assertRaises(agent.AgentError):
            agent.sanitize_request("   \n\t ")

    def test_request_is_collapsed_and_truncated(self) -> None:
        self.assertEqual(agent.sanitize_request("  a\n\nb\t"), "a b")
        self.assertEqual(
            len(agent.sanitize_request("x" * (agent.MAX_REQUEST_CHARS + 50))),
            agent.MAX_REQUEST_CHARS,
        )

    def test_credentials_are_redacted(self) -> None:
        text = "ghp_" + "a" * 36 + " sk-" + "b" * 24
        redacted = agent.redact(text)
        self.assertNotIn("ghp_", redacted)
        self.assertNotIn("sk-", redacted)


class PullRequestBodyTests(unittest.TestCase):
    def test_required_sections_present(self) -> None:
        body = agent.pull_request_body("request", None, "42", "telegram/42-request")
        self.assertIn("## Summary", body)
        self.assertIn("## Verification", body)
        self.assertIn("telegram/42-request", body)


if __name__ == "__main__":
    unittest.main()
