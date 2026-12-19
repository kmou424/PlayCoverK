#!/usr/bin/env python3
"""Local, network-free release regression tests."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from release_version import BASE_BUILD_NUMBER, REPO, git, resolve_version
from rolling_release import ensure_newer


class VersionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        git(self.root, "init", "-b", "dev")
        git(self.root, "config", "user.name", "Release fixture")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        self.baseline = self.commit("App.swift", "baseline")

    def commit(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        git(self.root, "add", name)
        git(self.root, "commit", "-m", content)
        return git(self.root, "rev-parse", "HEAD")

    def version(self, channel="dev"):
        return resolve_version(self.root, channel, self.baseline)

    def test_effective_commits_and_formal_tags(self):
        first = self.commit("App.swift", "code change")
        self.commit("docs/build.md", "documentation")
        self.commit(".github/ISSUE_TEMPLATE/bug.yml", "issue template")
        tip = self.commit("README.md", "readme")
        git(self.root, "tag", "v4.0.0-beta.1")
        git(self.root, "tag", "rolling-dev")
        version = self.version()
        self.assertEqual(version["version"], f"3.1.0+1.{tip[:7]}")
        self.assertEqual(version["plist_short_version"], "3.1.0")
        self.assertEqual(version["plist_build_number"], BASE_BUILD_NUMBER + 1)

        git(self.root, "tag", "-a", "v3.2.0", "-m", "formal release", first)
        version = self.version()
        self.assertEqual(version["version"], f"3.2.0+0.{tip[:7]}")
        self.assertEqual(version["plist_build_number"], BASE_BUILD_NUMBER + 1)
        next_tip = self.commit("Scripts/build.sh", "build change")
        version = self.version("main")
        self.assertEqual(version["version"], f"3.2.0+1.{next_tip[:7]}")
        self.assertEqual(version["plist_short_version"], "3.2.0")
        self.assertEqual(version["plist_build_number"], BASE_BUILD_NUMBER + 2)
        self.assertEqual(version["artifact_name"], f"PlayCoverK-main-3.2.0+1.{next_tip[:7]}-macos-arm64.zip")

    def test_first_parent_merge_and_stale_commit(self):
        git(self.root, "switch", "-c", "feature")
        self.commit("Feature.swift", "first feature commit")
        feature_tip = self.commit("Feature.swift", "second feature commit")
        git(self.root, "tag", "v9.0.0")
        git(self.root, "switch", "dev")
        dev_tip = self.commit("App.swift", "dev change")
        with self.assertRaisesRegex(ValueError, "Stale or divergent"):
            ensure_newer(self.root, dev_tip, feature_tip)
        git(self.root, "merge", "--no-ff", "feature", "-m", "merge feature")
        merge = git(self.root, "rev-parse", "HEAD")
        version = self.version()
        self.assertEqual(version["version"], f"3.1.0+2.{merge[:7]}")
        ensure_newer(self.root, merge, dev_tip)
        with self.assertRaisesRegex(ValueError, "Stale or divergent"):
            ensure_newer(self.root, dev_tip, merge)
        with self.assertRaisesRegex(ValueError, "already published"):
            ensure_newer(self.root, merge, merge)


class ReleaseCLITests(unittest.TestCase):
    def run_script(self, script, *args, success=True, env=None, root=REPO):
        result = subprocess.run(["python3", str(root / "Scripts" / script), *map(str, args)],
                                cwd=root, text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def test_cli_and_dry_run(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for channel in ("dev", "main"):
                with self.subTest(channel=channel):
                    output = directory / f"{channel}.output"
                    version = json.loads(self.run_script("release_version.py", "--channel", channel, "--json",
                                                       "--github-output", env={**os.environ, "GITHUB_OUTPUT": str(output)}).stdout)
                    self.assertRegex(version["plist_short_version"], r"^\d+\.\d+\.\d+$")
                    self.assertIsInstance(version["plist_build_number"], int)
                    self.assertEqual(dict(line.split("=", 1) for line in output.read_text().splitlines()),
                                     {key: str(value) for key, value in version.items()})
                    artifact = directory / version["artifact_name"]
                    with zipfile.ZipFile(artifact, "w") as zip_file:
                        zip_file.writestr("PlayCoverK.app/Contents/fixture", "test ZIP")
                    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
                    args = ("--channel", channel, "--artifact", artifact, "--dry-run")
                    result = self.run_script("rolling_release.py", *args, "--previous-commit", "HEAD^1")
                    for value in (f"Tag: rolling-{channel}", version["version"], version["commit"], digest,
                                  f"<!-- playcoverk-rolling: {channel} {version['commit']} -->", "Gatekeeper"):
                        self.assertIn(value, result.stdout)
                    result = self.run_script("rolling_release.py", *args, "--previous-commit", "HEAD", success=False)
                    self.assertIn("already published", result.stderr)

    def test_dry_run_rejects_older_commit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            git(REPO, "clone", "--shared", "--no-checkout", str(REPO), str(root))
            newer = git(root, "rev-parse", "HEAD")
            git(root, "checkout", "--detach", "HEAD^1")
            scripts = root / "Scripts"
            for name in ("release_version.py", "rolling_release.py"):
                shutil.copyfile(REPO / "Scripts" / name, scripts / name)
            version = resolve_version(root, "dev")
            artifact = Path(temp) / version["artifact_name"]
            with zipfile.ZipFile(artifact, "w") as zip_file:
                zip_file.writestr("PlayCoverK.app/Contents/fixture", "test ZIP")
            result = self.run_script("rolling_release.py", "--channel", "dev", "--artifact", artifact,
                                     "--dry-run", "--previous-commit", newer, root=root, success=False)
            self.assertIn("Stale or divergent", result.stderr)


if __name__ == "__main__":
    unittest.main()
