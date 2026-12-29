"""Offline negative tests for privileged PR-event workflow boundaries."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


class PullRequestCredentialContainmentTests(unittest.TestCase):
    def test_validate_config_never_injects_repository_pat(self):
        workflow = (WORKFLOWS / "validate-config.yml").read_text(encoding="utf-8")
        self.assertNotIn("secrets.SYNC_TOKEN", workflow)
        self.assertNotIn("secrets.GH_TOKEN", workflow)

    def test_fsa_helper_uses_trusted_base_and_no_token(self):
        workflow = (WORKFLOWS / "validate-config.yml").read_text(encoding="utf-8")
        # Match the job boundary, not merely the first two spaces in an indented line.
        job = workflow.split("  fsa-check:\n", 1)[1].split(
            "\n  validate-gitlab-subgroups:\n", 1
        )[0]
        self.assertIn("github.event.pull_request.base.sha || github.sha", job)
        self.assertIn("persist-credentials: false", job)
        self.assertNotIn("sparse-checkout:", job)
        self.assertNotIn("GH_TOKEN:", job)

    def test_ratchet_has_no_secret_or_checkout_credential(self):
        workflow = (WORKFLOWS / "validate-config.yml").read_text(encoding="utf-8")
        job = workflow.split("  ratchet-lint:", 1)[1].split(
            "\n  # ── Required status check gate", 1
        )[0]
        self.assertIn("persist-credentials: false", job)
        self.assertIn("github.com/sethvargo/ratchet@v0.12.0", job)
        self.assertNotIn("secrets.", job)
        self.assertNotIn("GITHUB_TOKEN:", job)
        self.assertNotIn("GH_TOKEN:", job)
        self.assertNotIn("install-security-tools.sh", job)

    def test_security_regression_job_is_read_only_and_required(self):
        workflow = (WORKFLOWS / "validate-config.yml").read_text(encoding="utf-8")
        job = workflow.split("  security-regression-tests:", 1)[1].split(
            "\n  ratchet-lint:", 1
        )[0]
        self.assertIn("contents: read", job)
        self.assertIn("persist-credentials: false", job)
        self.assertIn("python3 -m unittest discover", job)
        self.assertNotIn("secrets.", job)
        required = workflow.split("  ci-required:", 1)[1]
        self.assertIn("- security-regression-tests", required)

    def test_rebase_dispatch_is_confined_to_current_repository(self):
        workflow = (WORKFLOWS / "rebase-prs.yml").read_text(encoding="utf-8")
        self.assertNotIn("inputs.repo", workflow)
        self.assertNotIn("secrets.SYNC_TOKEN", workflow)
        self.assertNotIn("      repo:", workflow)
        self.assertIn("REPO: ${{ github.repository }}", workflow)
        self.assertIn("GH_TOKEN: ${{ github.token }}", workflow)


if __name__ == "__main__":
    unittest.main()
