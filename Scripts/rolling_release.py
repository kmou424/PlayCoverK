#!/usr/bin/env python3
"""Publish a verified ZIP to one fixed, mutable GitHub prerelease."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from release_version import CHANNELS, REPO, git, resolve_version


MARKER = re.compile(r"<!-- playcoverk-rolling: (dev|main) ([0-9a-f]{40}) -->\s*\Z")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_newer(root, candidate, previous, *, allow_same=False):
    if candidate == previous and allow_same:
        return
    if candidate == previous:
        raise ValueError(f"Commit {candidate} is already published")
    result = subprocess.run(["git", "merge-base", "--is-ancestor", previous, candidate], cwd=root)
    if result.returncode != 0:
        raise ValueError(f"Stale or divergent commit {candidate}; previous commit is {previous}")


def release_body(version, digest):
    channel = version["channel"]
    commit = version["commit"]
    notes = ("Development snapshots may contain experimental or incomplete changes."
             if channel == "dev" else "Main-line snapshots follow the main branch.")
    return (f"## PlayCoverK {channel} rolling release\n\n"
            f"{notes}\n\n"
            f"- Version: `{version['version']}`\n"
            f"- Commit: `{commit}`\n"
            f"- Build: `{version['plist_build_number']}`\n"
            f"- ZIP: `{version['artifact_name']}`\n"
            f"- SHA-256: `{digest}`\n\n"
            "The app is ad-hoc signed for Apple Silicon macOS and is not Developer ID signed or notarized. "
            "Gatekeeper may require manual approval. Verify the ZIP checksum before installing.\n\n"
            f"<!-- playcoverk-rolling: {channel} {commit} -->")


def gh(*args):
    return subprocess.check_output(["gh", *args], cwd=REPO, text=True).strip()


def find_release(tag):
    # The paginated list includes drafts and distinguishes absence from API/auth failures.
    result = gh("api", "--paginate", "repos/{owner}/{repo}/releases", "--jq",
                f'.[] | select(.tag_name == "{tag}")')
    if not result:
        return None
    releases = [json.loads(line) for line in result.splitlines()]
    if len(releases) != 1:
        raise ValueError(f"Multiple releases found for {tag}")
    return releases[0]


def publish(version, artifact, digest, body):
    channel = version["channel"]
    candidate = version["commit"]
    tag = f"rolling-{channel}"
    ref = f"refs/tags/{tag}"
    release = find_release(tag)
    if release:
        if not release["prerelease"] or release.get("immutable"):
            raise ValueError(f"{tag} must be a mutable prerelease")
        marker = MARKER.search(release["body"] or "")
        if not marker or marker.group(1) != channel:
            raise ValueError(f"Missing or invalid publication marker for {tag}")
        ensure_newer(REPO, candidate, marker.group(2), allow_same=release["draft"])

    # The remote tag also protects against rollback after a partially completed run.
    remote_refs = dict(line.split("\t", 1)[::-1] for line in
                       git(REPO, "ls-remote", "--tags", "origin", ref, ref + "^{}").splitlines())
    previous_tag = remote_refs.get(ref, "")
    if previous_tag:
        ensure_newer(REPO, candidate, remote_refs.get(ref + "^{}", previous_tag), allow_same=True)
    if previous_tag != candidate:
        subprocess.run(["git", "push", f"--force-with-lease={ref}:{previous_tag}",
                        "origin", f"{candidate}:{ref}"], cwd=REPO, check=True)

    title = f"PlayCoverK {channel} {version['version']}"
    if not release:
        # Keep first-time publication private until the ZIP is uploaded.
        gh("release", "create", tag, "--verify-tag", "--draft", "--prerelease",
           "--latest=false", "--title", title, "--notes", body)
        release = find_release(tag)
        if not release:
            raise ValueError(f"Draft release {tag} was not created")

    asset_name = artifact.name
    existing = next((asset for asset in release["assets"] if asset["name"] == asset_name), None)
    expected_digest = f"sha256:{digest}"
    if not existing or existing.get("digest") != expected_digest or existing["state"] != "uploaded":
        gh("release", "upload", tag, str(artifact), "--clobber")
    release = find_release(tag)
    if not release:
        raise ValueError(f"Release {tag} disappeared during upload")
    uploaded = next((asset for asset in release["assets"] if asset["name"] == asset_name), None)
    if not uploaded or uploaded["state"] != "uploaded" or uploaded["size"] != artifact.stat().st_size:
        raise ValueError(f"ZIP upload to {tag} is incomplete")
    if uploaded.get("digest") and uploaded["digest"] != expected_digest:
        raise ValueError(f"Uploaded ZIP checksum mismatch for {tag}")

    for asset in release["assets"]:
        if asset["name"] != asset_name:
            gh("release", "delete-asset", tag, asset["name"], "--yes")
    # Advance the published marker only after the desired asset set is ready.
    gh("release", "edit", tag, "--verify-tag", "--prerelease", "--draft=false",
       "--latest=false", "--title", title, "--notes", body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=CHANNELS, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true", help="Print release metadata without accessing GitHub")
    parser.add_argument("--previous-commit", help="Simulate a published commit during a dry run")
    args = parser.parse_args()
    if args.previous_commit and not args.dry_run:
        parser.error("--previous-commit requires --dry-run")
    try:
        version = resolve_version(REPO, args.channel)
        artifact = args.artifact.resolve()
        if not artifact.is_file() or artifact.name != version["artifact_name"]:
            raise ValueError(f"Expected ZIP artifact named {version['artifact_name']}")
        if args.previous_commit:
            previous = git(REPO, "rev-parse", "--verify", f"{args.previous_commit}^{{commit}}")
            ensure_newer(REPO, version["commit"], previous)
        digest = sha256(artifact)
        body = release_body(version, digest)
        if args.dry_run:
            print(f"Tag: rolling-{args.channel}\n\n{body}")
        else:
            publish(version, artifact, digest, body)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Release error: {error}\n")


if __name__ == "__main__":
    main()
