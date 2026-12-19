#!/usr/bin/env python3
"""Verify the enhanced edition's localization and synthetic container migration."""

import hashlib
import os
import plistlib
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


REPO = Path(__file__).resolve().parent.parent
MIGRATION = REPO / "Scripts/migrate-playcover-container.py"


def read_localization(language):
    path = REPO / "PlayCover" / f"{language}.lproj" / "Localizable.strings"
    pattern = r'^\s*"((?:[^"\\]|\\.)*)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;'
    matches = re.findall(pattern, path.read_text(encoding="utf-8-sig"), re.MULTILINE)
    values = dict(matches)
    assert len(values) == len(matches), f"Duplicate localization key in {language}"
    return values


def verify_localization():
    english = read_localization("en")
    chinese = read_localization("zh-Hans")
    assert english.keys() == chinese.keys(), (english.keys() - chinese.keys(), chinese.keys() - english.keys())
    relevant = {"settings.text.scaler", "settings.picker.windowFixMethod.help", "alert.download.downloadAnyway", "Ok"}
    settings_view = (REPO / "PlayCover/Views/AppSettingsView.swift").read_text()
    enhancement_view = settings_view.split("struct EnhancementsView: View {", 1)[1].split("struct MiscView:", 1)[0]
    relevant.update(re.findall(r'"((?:settings|button)\.[A-Za-z0-9_.]+)"', enhancement_view))
    relevant.add("settings.tab.enhancements")
    relevant.add("button.OK")
    assert relevant <= english.keys(), relevant - english.keys()
    assert all(english[key] and chinese[key] for key in relevant)
    assert not {"alert.kmImported", "settings.resetKmCompleted"} & chinese.keys()
    print(f"Localization: {len(english)} English keys, {len(chinese)} Simplified Chinese keys, "
          f"0 missing, {len(relevant)} affected UI keys checked")


def snapshot(root):
    result = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if path.is_symlink():
            result[relative] = ("link", path.readlink())
        elif path.is_dir():
            result[relative] = ("dir",)
        elif path.name == ".config.plist":
            data = path.read_bytes()
            result[relative] = ("config", data.startswith(b"bplist00"), plistlib.loads(data))
        else:
            result[relative] = ("file", hashlib.sha256(path.read_bytes()).hexdigest())
    return result


def layout(root):
    return set(path.relative_to(root) for path in root.rglob("*"))


def run_migration(source, destination, expect_success=True):
    result = subprocess.run([sys.executable, str(MIGRATION), "--from", str(source), "--to", str(destination)],
                            capture_output=True, text=True)
    assert (result.returncode == 0) == expect_success, result.stdout + result.stderr
    print(result.stdout.strip() or result.stderr.strip())


def verify_migration():
    with tempfile.TemporaryDirectory(prefix="playcoverk-migration-fixture-") as temp:
        root = Path(temp)
        old = root / "io.playcover.PlayCover"
        new = root / "moe.kmou424.PlayCoverK"
        for folder in ("Keymapping/com.example.xml", "Keymapping/com.example.binary", "PlayChain",
                       "App Settings", "Applications/Test.app", "empty folder"):
            (old / folder).mkdir(parents=True)

        external = (root / "io.playcover.PlayCover-unrelated" / "keymap.plist").as_uri()
        original_configs = {}
        for bundle, fmt in (("com.example.xml", plistlib.FMT_XML), ("com.example.binary", plistlib.FMT_BINARY)):
            base = old / "Keymapping" / bundle
            default = base / "默认 map #1.plist"
            other = base / "second.plist"
            default.write_bytes(plistlib.dumps({"key": "original mapping"}, fmt=fmt))
            other.write_bytes(plistlib.dumps({"key": "second mapping"}, fmt=fmt))
            # Foundation's Codable URL representation contains a relative URL string.
            config = {"defaultKm": {"relative": default.as_uri()},
                      "keymapOrder": [{"relative": default.as_uri()}, {"relative": other.as_uri()}, external],
                      "otherMetadata": old.as_uri()}
            config_path = base / ".config.plist"
            config_path.write_bytes(plistlib.dumps(config, fmt=fmt, sort_keys=False))
            original_configs[config_path.relative_to(old)] = config

        with sqlite3.connect(old / "PlayChain" / "com.example.fixture.db") as database:
            database.execute("CREATE TABLE fixture (value BLOB)")
            database.execute("INSERT INTO fixture VALUES (?)", (b"synthetic database payload",))
        (old / "PlayChain" / "com.example.locked.keyCover").write_bytes(b"synthetic encrypted file\x00\xff")
        (old / "App Settings" / "com.example.xml.plist").write_bytes(plistlib.dumps({"bypass": False}))
        (old / "Applications" / "Test.app" / "fixture").write_bytes(b"synthetic app bytes")
        (old / "relative-link").symlink_to("Applications/Test.app")

        original = snapshot(old)
        original_layout = layout(old)
        original_inode = old.stat().st_ino
        new.mkdir()
        run_migration(old, new, expect_success=False)
        assert snapshot(old) == original and not list(new.iterdir())
        new.rmdir()
        bad_config = old / "Keymapping" / "com.example.xml" / ".config.plist"
        bad_bytes = bad_config.read_bytes()
        bad_config.write_bytes(b"invalid plist")
        run_migration(old, new, expect_success=False)
        assert old.is_dir() and not new.exists() and bad_config.read_bytes() == b"invalid plist"
        bad_config.write_bytes(bad_bytes)

        # The second config cannot be atomically replaced. The first must be restored
        # and the directory rename rolled back without merging or retaining a copy.
        if os.geteuid() != 0:
            read_only = old / "Keymapping/com.example.xml"
            read_only.chmod(0o555)
            try:
                run_migration(old, new, expect_success=False)
                assert snapshot(old) == original and not new.exists()
            finally:
                read_only.chmod(0o755)

        run_migration(old, new)
        assert not old.exists() and new.stat().st_ino == original_inode
        assert layout(new) == original_layout
        forward = snapshot(new)
        for relative, expected in original.items():
            if relative not in original_configs:
                assert forward[relative] == expected, relative
                continue
            _, fmt, actual = forward[relative]
            config = original_configs[relative]
            assert fmt == expected[1]
            assert actual["defaultKm"]["relative"] == config["defaultKm"]["relative"].replace(old.as_uri(), new.as_uri())
            assert actual["keymapOrder"] == [
                {"relative": item["relative"].replace(old.as_uri(), new.as_uri())} if isinstance(item, dict) else item
                for item in config["keymapOrder"]
            ]
            assert actual["otherMetadata"] == config["otherMetadata"]

        run_migration(new, old)
        assert not new.exists() and old.stat().st_ino == original_inode
        assert snapshot(old) == original, "Container did not round-trip"
        print("Migration: collision and malformed plist rejected; forward/reverse layout, XML and binary plists, "
              "keymapping URLs, unrelated URLs, symlink, SQLite and encrypted bytes passed")
        if os.geteuid() != 0:
            print("Migration: write failure rolled back the completed rewrite and directory rename")


if __name__ == "__main__":
    verify_localization()
    verify_migration()
