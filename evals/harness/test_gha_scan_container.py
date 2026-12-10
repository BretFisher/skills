"""github-actions-workflow-pro scan.sh and validate.sh container option, run by make eval-test.

A stub `docker` records the command line, so the tests need no Docker daemon and no scanner.
"""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[2] / "plugins/devops/skills/github-actions-workflow-pro/scripts"
SCAN = SCRIPTS / "scan.sh"
VALIDATE = SCRIPTS / "validate.sh"
BASH = shutil.which("bash")
TOKEN = "tok_value_that_must_stay_out_of_argv"

DOCKER_STUB = """#!/bin/sh
if [ "$1" = info ]; then exit "${STUB_DOCKER_INFO:-0}"; fi
for arg in "$@"; do echo "ARG:$arg"; done
echo "ENV:GH_TOKEN=${GH_TOKEN:+set}"
echo "ENV:GITHUB_TOKEN=${GITHUB_TOKEN:+set}"
"""


class ScanContainerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        # PATH holds only what the scripts call, so a scanner installed on this machine is not found.
        self.bin = root / "bin"
        self.bin.mkdir()
        for name in ("bash", "env", "git", "sed", "dirname"):
            (self.bin / name).symlink_to(shutil.which(name))
        docker = self.bin / "docker"
        docker.write_text(DOCKER_STUB)
        docker.chmod(0o755)
        self.repo = root / "repo"
        (self.repo / ".github/workflows").mkdir(parents=True)
        (self.repo / ".github/workflows/ci.yaml").write_text("name: CI\n")
        self.git("init", "-q")
        self.git("remote", "add", "origin", "https://github.com/example-owner/example-repo.git")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def run_script(self, script, *args, env=None, cwd=None):
        environment = {"PATH": str(self.bin), "HOME": self.temp.name, "GH_TOKEN": TOKEN, **(env or {})}
        return subprocess.run([BASH, str(script), *args], cwd=cwd or self.repo, env=environment,
                              capture_output=True, text=True)

    def docker_args(self, result):
        return [line[4:] for line in result.stdout.splitlines() if line.startswith("ARG:")]

    def test_probe_states(self):
        self.assertEqual(self.run_script(SCAN, "--probe", "zizmor").returncode, 5)
        absent = self.run_script(SCAN, "--probe", "zizmor").stdout
        self.assertTrue(absent.startswith("absent "), absent)
        self.assertIn("--container", absent)
        for tool in ("actionlint", "zizmor", "poutine", "gasa"):
            with self.subTest(tool=tool):
                result = self.run_script(SCAN, "--container", "--probe", tool)
                self.assertEqual((result.returncode, result.stdout.strip()), (0, "container"))
        pinact = self.run_script(SCAN, "--container", "--probe", "pinact")
        self.assertEqual(pinact.returncode, 5)
        self.assertNotIn("--container", pinact.stdout)

    def test_docker_not_running_is_absent(self):
        result = self.run_script(SCAN, "--container", "zizmor", ".", env={"STUB_DOCKER_INFO": "1"})
        self.assertEqual(result.returncode, 5)
        self.assertIn("Docker daemon", result.stderr)

    def test_zizmor_token_passes_by_name(self):
        workflows = self.repo / ".github"
        result = self.run_script(SCAN, "--container", "zizmor", "--collect=all", "workflows", cwd=workflows)
        args = self.docker_args(result)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(TOKEN, " ".join(args))
        self.assertIn("GH_TOKEN", args)
        self.assertEqual(args[args.index("GH_TOKEN") - 1], "-e")
        self.assertIn(f"{self.repo}:{self.repo}:ro", args)
        self.assertEqual(args[args.index("-w") + 1], str(workflows))
        image = args.index(next(a for a in args if a.startswith("ghcr.io/zizmorcore/zizmor:")))
        self.assertRegex(args[image], r":\d+\.\d+\.\d+@sha256:[0-9a-f]{64}$")
        self.assertEqual(args[image + 1:], ["--collect=all", "workflows"])
        self.assertIn("ENV:GH_TOKEN=set", result.stdout)

    def test_actionlint_gets_no_token(self):
        result = self.run_script(SCAN, "--container", "actionlint", ".github/workflows/ci.yaml")
        args = self.docker_args(result)
        self.assertNotIn("GH_TOKEN", args)
        self.assertNotIn("GITHUB_TOKEN", args)
        self.assertEqual(args[-1], ".github/workflows/ci.yaml")

    def test_gasa_gets_repo_from_origin(self):
        for remote in ("https://github.com/example-owner/example-repo.git",
                       "git@github.com:example-owner/example-repo.git",
                       "ssh://git@github.com/example-owner/example-repo"):
            with self.subTest(remote=remote):
                self.git("remote", "set-url", "origin", remote)
                args = self.docker_args(self.run_script(SCAN, "--container", "gasa", "run", "--format", "json"))
                self.assertEqual(args[-4:], ["run", "--format", "json", "example-owner/example-repo"])
                self.assertEqual(args[args.index("GITHUB_TOKEN") - 1], "-e")
                self.assertNotIn(TOKEN, " ".join(args))

    def test_gasa_keeps_a_named_repo_and_skips_other_hosts(self):
        args = self.docker_args(self.run_script(SCAN, "--container", "gasa", "run", "other/repo"))
        self.assertEqual(args[-2:], ["run", "other/repo"])
        self.git("remote", "set-url", "origin", "git@gitlab.com:example-owner/example-repo.git")
        args = self.docker_args(self.run_script(SCAN, "--container", "gasa", "run", "--format", "json"))
        self.assertEqual(args[-3:], ["run", "--format", "json"])

    def test_validate_runs_images_and_reports_pinact_absent(self):
        result = self.run_script(VALIDATE, "--container", ".github/workflows/ci.yaml")
        self.assertEqual(result.returncode, 0, result.stderr)
        for tool in ("actionlint", "zizmor", "poutine"):
            self.assertIn(f"{tool}: clean", result.stdout)
        self.assertIn("pinact: absent (", result.stdout)
        self.assertTrue(result.stdout.rstrip().endswith("validate: clean (absent: pinact)"), result.stdout)

    def test_validate_without_container_reports_every_tool_absent(self):
        result = self.run_script(VALIDATE, ".github/workflows/ci.yaml")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("zizmor: absent (install commands for this OS: references/install-tools.md; or add --container", result.stdout)
        self.assertTrue(result.stdout.rstrip().endswith("validate: clean (absent: actionlint zizmor poutine pinact)"))


if __name__ == "__main__":
    unittest.main()
