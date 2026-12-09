"""The pre-push hook (AA-1271): mode selection, hook input handling, and its commands still match CI.

stdlib unittest; run: python3 -B -m unittest discover -s tests. Only --plan and the hook-input branch run the script;
no check tool is invoked here.
"""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "pre-push.sh"
HOOK = ROOT / ".githooks" / "pre-push"
CI = ROOT / ".github" / "workflows" / "ci.yml"
SECRET_SCAN = ROOT / ".github" / "workflows" / "secret-scan.yml"
ZERO = "0" * 40


def run(*args: str, stdin: str = "", env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    full_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "AA_PREPUSH"}
    full_env.update(env or {})
    return subprocess.run(["bash", str(SCRIPT), *args], cwd=ROOT, input=stdin, capture_output=True, text=True,
                          env=full_env, timeout=60)


class PlanTest(unittest.TestCase):
    def test_fast_mode_runs_the_ci_checks_but_not_the_browser(self) -> None:
        out = run("--plan").stdout.splitlines()
        self.assertEqual(out[0], "mode fast, base origin/main")
        self.assertEqual([line for line in out if line.startswith("check ")],
                         ["check unit", "check site", "check html-validate", "check lean", "check gitleaks"])

    def test_full_mode_adds_the_browser_check_and_the_axe_gate(self) -> None:
        for args, env in ((("--plan", "--full"), None), (("--plan",), {"AA_PREPUSH": "full"})):
            with self.subTest(args=args, env=env):
                out = run(*args, env=env).stdout
                self.assertIn("mode full", out)
                self.assertIn("check browser\ncheck axe", out)

    def test_base_comes_from_the_environment(self) -> None:
        self.assertIn("base origin/feature-x", run("--plan", env={"AA_PREPUSH_BASE": "origin/feature-x"}).stdout)

    def test_unknown_option_is_refused(self) -> None:
        r = run("--nope")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown option", r.stderr)


class HookInputTest(unittest.TestCase):
    def test_a_branch_deletion_only_runs_nothing(self) -> None:
        r = run("--hook", "origin", "https://example.invalid/repo.git",
                stdin=f"(delete) {ZERO} refs/heads/old-branch {'1' * 40}\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("== unit", r.stdout)

    def test_a_pushed_commit_other_than_head_is_refused(self) -> None:
        r = run("--hook", "origin", "https://example.invalid/repo.git",
                stdin=f"refs/heads/other {'2' * 40} refs/heads/other {ZERO}\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not the pushed refs/heads/other", r.stderr)


class HookFileTest(unittest.TestCase):
    def test_hook_runs_the_script_from_the_top_level_without_git_variables(self) -> None:
        text = HOOK.read_text(encoding="utf-8")
        self.assertIn('cd "$root"', text)
        self.assertIn("unset $(git rev-parse --local-env-vars)", text)
        self.assertIn('exec bash "$root/scripts/pre-push.sh" --hook "$@"', text)
        self.assertTrue(os.access(HOOK, os.X_OK), "git runs the hook file directly: it must be executable")


class CommandsMatchCiTest(unittest.TestCase):
    """A CI step that changes must change in the script too: each pair is (fragment in CI, fragment in the script)."""

    PAIRS = (
        (CI, "-m unittest discover -s tests", "-m unittest discover -s tests"),
        (CI, "tools/build.py --out dist", "tools/build.py --out \"$DIST/dist\""),
        (CI, "tools/check_site.py dist", "tools/check_site.py \"$DIST/dist\""),
        (CI, "npx --no-install html-validate", "npx --no-install html-validate"),
        (CI, "npx --no-install playwright test", "npx --no-install playwright test"),
        (CI, "tools/kit/axe-gate.mjs check --baseline tests/browser/axe-baseline.json --results test-results/a11y",
         "tools/kit/axe-gate.mjs check --baseline tests/browser/axe-baseline.json --results test-results/a11y"),
        (CI, "tools/repo/lean_guard.py --base", "tools/repo/lean_guard.py --base"),
        (SECRET_SCAN, ".gitleaks.toml", "--config .gitleaks.toml --redact"),
    )

    def test_each_ci_command_has_its_local_copy(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        for workflow, in_ci, in_script in self.PAIRS:
            with self.subTest(command=in_ci):
                self.assertIn(in_ci, workflow.read_text(encoding="utf-8"))
                self.assertIn(in_script, script)


if __name__ == "__main__":
    unittest.main()
