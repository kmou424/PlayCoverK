#!/usr/bin/env python3
"""Compute a rolling release identity from the fork's first-parent history."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parent.parent
FORK_BASELINE = "24bbed786fe1d5acfb0ffc2e619e126bdc09f22b"
BASE_VERSION = "3.1.0"
BASE_BUILD_NUMBER = 1633
CHANNELS = ("dev", "main")
NUMBER = r"(?:0|[1-9][0-9]*)"
FORMAL_TAG = re.compile(rf"v({NUMBER}\.{NUMBER}\.{NUMBER})")
NON_CODE_PREFIXES = ("docs/", ".github/ISSUE_TEMPLATE/", ".github/PULL_REQUEST_TEMPLATE/")
NON_CODE_FILES = {"LICENSE", "CODEOWNERS", ".gitignore", ".github/CODEOWNERS",
                  ".github/FUNDING.yml", ".github/release.yml"}


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root).decode(errors="surrogateescape").rstrip("\n")


def effective(path):
    return bool(path and not (path.startswith(NON_CODE_PREFIXES)
                             or path.lower().endswith((".md", ".rst"))
                             or path in NON_CODE_FILES))


def resolve_version(root, channel, baseline=FORK_BASELINE):
    if channel not in CHANNELS:
        raise ValueError(f"Unknown channel: {channel}")
    if git(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("A complete Git history is required (checkout fetch-depth: 0)")

    history = git(root, "rev-list", "--first-parent", "--reverse", "HEAD").splitlines()
    if baseline not in history:
        raise ValueError(f"Fork baseline {baseline} is missing from HEAD's first-parent history")
    history = history[history.index(baseline):]
    positions = {commit: i for i, commit in enumerate(history)}
    anchor = -1
    base_version = BASE_VERSION
    for tag in git(root, "tag", "--list", "v*").splitlines():
        match = FORMAL_TAG.fullmatch(tag)
        if not match:
            continue
        commit = git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}")
        index = positions.get(commit)
        if index is None or index < anchor:
            continue
        version = match.group(1)
        if index > anchor or tuple(map(int, version.split("."))) > tuple(map(int, base_version.split("."))):
            anchor, base_version = index, version

    total = count = 0
    for index, commit in enumerate(history[1:], 1):
        paths = git(root, "diff-tree", "-r", "--no-renames", "--name-only", "-z", history[index - 1], commit)
        if any(effective(path) for path in paths.split("\0")):
            total += 1
            if index > max(anchor, 0):
                count += 1

    commit = history[-1]
    version = f"{base_version}+{count}.{commit[:7]}"
    return {
        "channel": channel,
        "version": version,
        "commit": commit,
        "effective_commit_count": count,
        "plist_short_version": base_version,
        "plist_build_number": BASE_BUILD_NUMBER + total,
        "artifact_name": f"PlayCoverK-{channel}-{version}-macos-arm64.zip",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=CHANNELS, default="dev")
    parser.add_argument("--json", action="store_true", help="Print all version fields as JSON")
    parser.add_argument("--github-output", nargs="?", const="", metavar="PATH",
                        help="Append version fields to PATH (defaults to GITHUB_OUTPUT)")
    args = parser.parse_args()
    try:
        version = resolve_version(REPO, args.channel)
        if args.github_output is not None:
            path = args.github_output or os.getenv("GITHUB_OUTPUT")
            if not path:
                raise ValueError("--github-output requires a path or GITHUB_OUTPUT")
            with open(path, "a", encoding="utf-8") as output:
                for key, value in version.items():
                    print(f"{key}={value}", file=output)
        print(json.dumps(version, indent=2) if args.json else version["version"])
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Version error: {error}\n")


if __name__ == "__main__":
    main()
