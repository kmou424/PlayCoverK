#!/usr/bin/env python3
"""Move an offline PlayCover container between two sibling directories."""

import argparse
import os
import plistlib
import stat
import tempfile
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit


def replace_prefix(path, source, destination):
    if path == destination or path.startswith(destination + "/"):
        raise ValueError(f"URL already points into the destination: {path}")
    if path == source or path.startswith(source + "/"):
        return destination + path[len(source):]
    return path


def rewrite_urls(value, source, destination):
    if isinstance(value, str):
        if value.startswith("file:"):
            url = urlsplit(value)
            if url.netloc not in ("", "localhost"):
                return value
            path = unquote(url.path)
            rewritten = replace_prefix(path, source, destination)
            if rewritten != path:
                return urlunsplit(url._replace(path=quote(rewritten, safe="/")))
        elif value.startswith("/"):
            return replace_prefix(value, source, destination)
        return value
    if isinstance(value, list):
        return [rewrite_urls(item, source, destination) for item in value]
    if isinstance(value, dict):
        return {key: rewrite_urls(item, source, destination) for key, item in value.items()}
    return value


def plan_rewrites(source, destination):
    keymapping = source / "Keymapping"
    if keymapping.is_symlink():
        raise ValueError("Keymapping must not be a symbolic link")
    if not keymapping.exists():
        return []
    if not keymapping.is_dir():
        raise ValueError("Keymapping must be a directory")

    rewrites = []
    for app in sorted(keymapping.iterdir()):
        if app.is_symlink():
            raise ValueError(f"Keymapping entry must not be a symbolic link: {app.name}")
        config = app / ".config.plist"
        if config.is_symlink():
            raise ValueError(f"Keymapping config must not be a symbolic link: {app.name}")
        if not config.exists():
            continue
        if not config.is_file():
            raise ValueError(f"Keymapping config must be a regular file: {app.name}")
        original = config.read_bytes()
        decoded = plistlib.loads(original)
        if not isinstance(decoded, dict) or "defaultKm" not in decoded:
            raise ValueError(f"Invalid keymapping config: {app.name}")
        updated = decoded.copy()
        for key in ("defaultKm", "keymapOrder"):
            if key in updated:
                updated[key] = rewrite_urls(updated[key], str(source), str(destination))
        if updated != decoded:
            fmt = plistlib.FMT_BINARY if original.startswith(b"bplist00") else plistlib.FMT_XML
            rewritten = plistlib.dumps(updated, fmt=fmt, sort_keys=False)
            rewrites.append((config.relative_to(source), original, rewritten, config.stat()))
    return rewrites


def atomic_write(path, data, metadata):
    fd, temporary = tempfile.mkstemp(prefix=".migration-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(data)
            os.fchmod(output.fileno(), stat.S_IMODE(metadata.st_mode))
            output.flush()
            os.fsync(output.fileno())
        os.utime(temporary, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def migrate(source, destination):
    source = Path(os.path.abspath(source))
    destination = Path(os.path.abspath(destination))
    if source == destination or source.parent != destination.parent:
        raise ValueError("Choose two distinct sibling directories for an atomic rename")
    if source.is_symlink() or not source.is_dir():
        raise ValueError("The source must be an existing directory, not a symbolic link")
    if os.path.lexists(destination):
        raise ValueError("The destination already exists; no directories were merged")

    # Parse every affected config before moving anything. Only the two URL fields are rewritten.
    rewrites = plan_rewrites(source, destination)
    source.rename(destination)
    try:
        for relative, _, rewritten, metadata in rewrites:
            atomic_write(destination / relative, rewritten, metadata)
    except BaseException:
        for relative, original, _, metadata in rewrites:
            path = destination / relative
            if path.read_bytes() != original:
                atomic_write(path, original, metadata)
        destination.rename(source)
        raise
    print(f"Moved {source} to {destination}; rewrote {len(rewrites)} keymapping configs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="source", required=True, type=Path)
    parser.add_argument("--to", dest="destination", required=True, type=Path)
    args = parser.parse_args()
    try:
        migrate(args.source, args.destination)
    except (OSError, ValueError, plistlib.InvalidFileException) as error:
        parser.exit(1, f"Migration failed: {error}\n")


if __name__ == "__main__":
    main()
