"""Workflow rules for a public repo (stdlib unittest; run: python3 -B -m unittest discover -s tests).

Every aws-actions/configure-aws-credentials step must set mask-aws-account-id: true. The run logs of this repo are
public; GitHub masks a secret only as the whole string, so the assumed-role ARN in an AccessDenied message would print
the account id although the role ARN secret is masked.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
STEP_START = re.compile(r"^(\s*)- ")


def credential_steps(text: str) -> list[str]:
    """The text of every step that uses configure-aws-credentials (from its '- ' line to the next step or less indent)."""
    lines = text.splitlines()
    steps: list[str] = []
    for i, line in enumerate(lines):
        m = STEP_START.match(line)
        if not m:
            continue
        indent = len(m.group(1))
        body = [line]
        for nxt in lines[i + 1:]:
            if nxt.strip() and (len(nxt) - len(nxt.lstrip())) <= indent:
                break
            body.append(nxt)
        step = "\n".join(body)
        if re.search(r"uses:\s*aws-actions/configure-aws-credentials@", step):
            steps.append(step)
    return steps


class WorkflowTest(unittest.TestCase):
    def test_aws_credentials_steps_mask_the_account_id(self) -> None:
        found = 0
        for path in sorted(WORKFLOWS.glob("*.y*ml")):
            for step in credential_steps(path.read_text(encoding="utf-8")):
                found += 1
                with self.subTest(workflow=path.name):
                    self.assertRegex(step, r"(?m)^\s*mask-aws-account-id:\s*['\"]?true['\"]?\s*$")
        self.assertGreaterEqual(found, 1, "the deploy workflow assumes an AWS role")

    def test_rule_catches_a_step_without_the_flag(self) -> None:
        text = (
            "    steps:\n"
            "      - name: creds\n"
            "        uses: aws-actions/configure-aws-credentials@abc # v6\n"
            "        with:\n"
            "          aws-region: us-west-1\n"
            "      - name: next\n"
            "        run: mask-aws-account-id: true\n"
        )
        steps = credential_steps(text)
        self.assertEqual(len(steps), 1)
        self.assertNotRegex(steps[0], r"(?m)^\s*mask-aws-account-id:\s*true\s*$")


class BuildNeedsPackagesTest(unittest.TestCase):
    def test_npm_ci_runs_before_every_build(self) -> None:
        """tools/build.py copies the fonts from node_modules: a workflow that builds must run `npm ci` first."""
        found = 0
        for path in sorted(WORKFLOWS.glob("*.y*ml")):
            text = path.read_text(encoding="utf-8")
            for job in re.split(r"(?m)^  [\w-]+:\n", text)[1:]:
                build_at = job.find("tools/build.py")
                if build_at == -1:
                    continue
                found += 1
                with self.subTest(workflow=path.name):
                    ci_at = job.find("npm ci")
                    self.assertTrue(0 <= ci_at < build_at, "npm ci must come before tools/build.py in the job")
        self.assertGreaterEqual(found, 3, "CI site, CI browser and the deploy build the site")


class DeployLegalPagesTest(unittest.TestCase):
    def test_clean_addresses_are_uploaded_as_html_and_checked_live(self) -> None:
        """tools/build.py writes privacy, terms, cookies and security without a suffix: the deploy must upload them in
        the HTML sync (content type text/html), keep them out of the asset sync, and check each one live."""
        text = (WORKFLOWS / "deploy.yml").read_text(encoding="utf-8")
        self.assertIn("find dist -maxdepth 1 -type f ! -name '*.*'", text)
        self.assertRegex(text, r'--exclude "\*\.html" "\$\{skip\[@\]\}"')
        self.assertRegex(text, r'--include "\*\.html" "\$\{clean\[@\]\}"[^\n]*\\\n\s*--content-type "text/html')
        self.assertIn("for legal in privacy terms cookies security; do", text)


class AccessibilityGateTest(unittest.TestCase):
    def test_browser_job_gates_axe_and_ratchets_the_baseline(self) -> None:
        """AA-1385: after the headless run, CI compares the axe records with the baseline through the kit copy
        (--strict, so an unseeded page fails too), and the baseline may only shrink against the base commit's file."""
        text = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
        job = re.split(r"(?m)^  browser:\n", text)[1].split("\n  lean:\n")[0]
        run_at = job.find("playwright test")
        check = re.search(
            r"node tools/kit/axe-gate\.mjs check --baseline tests/browser/axe-baseline\.json --results test-results/a11y"
            r" --summary \"\$GITHUB_STEP_SUMMARY\" --strict",
            job,
        )
        self.assertIsNotNone(check, "the browser job runs the axe gate with --strict")
        self.assertTrue(0 <= run_at < check.start(), "the gate reads the records the headless run writes")
        self.assertIn('git show "$BASE_SHA:tests/browser/axe-baseline.json"', job)
        self.assertIn('node tools/kit/axe-gate.mjs shrink "$BASE_FILE" tests/browser/axe-baseline.json', job)

    def test_axe_spec_writes_where_the_gate_reads(self) -> None:
        spec = (ROOT / "tests" / "browser" / "axe.spec.mjs").read_text(encoding="utf-8")
        self.assertIn('"test-results/a11y"', spec)
        self.assertIn('from "../../tools/kit/axe-gate.mjs"', spec)
        self.assertIn(".options(axeRunOptions())", spec)


if __name__ == "__main__":
    unittest.main()
