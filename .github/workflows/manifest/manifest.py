#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import bikeshed

_SUNSET_RE = re.compile(r"(?:^|\s)sunset=")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Regenerate the manifest for a Bikeshed boilerplate channel.")
    parser.add_argument(
        "--dir",
        default="boilerplate-v1",
        help="Boilerplate directory relative to repo root (default: boilerplate-v1).",
    )
    parser.add_argument(
        "--manifest",
        default="manifest-v1.kdl",
        help="Manifest path relative to repo root (default: manifest-v1.kdl).",
    )
    parser.add_argument(
        "--expected-version",
        type=int,
        default=None,
        help="Fail without writing if the generated manifest version differs from this integer.",
    )
    return parser.parse_args(argv)


def has_sunset_marker(text: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        return stripped.startswith("manifest") and _SUNSET_RE.search(stripped) is not None
    return False


def update_manifest(args: argparse.Namespace) -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    rel_dir = Path(args.dir).as_posix().rstrip("/")
    rel_manifest = Path(args.manifest).as_posix()
    channel_dir = repo_root / rel_dir
    manifest_path = repo_root / rel_manifest

    if not channel_dir.is_dir():
        msg = f"Boilerplate channel directory not found: {rel_dir}"
        raise RuntimeError(msg)

    old_manifest = None
    if manifest_path.is_file():
        old_text = manifest_path.read_text(encoding="utf-8")
        if has_sunset_marker(old_text):
            msg = f"Refusing to update retired channel '{rel_dir}': {rel_manifest} contains a sunset marker."
            raise RuntimeError(msg)
        old_manifest = bikeshed.update.Manifest.fromString(old_text)

    new_manifest = bikeshed.update.Manifest.fromPath(str(channel_dir))
    if not new_manifest.entries:
        msg = f"Refusing to write {rel_manifest}: channel '{rel_dir}' contains zero files."
        raise RuntimeError(msg)
    actual_version = int(new_manifest.version)
    if args.expected_version is not None and actual_version != args.expected_version:
        msg = (
            f"Refusing to write {rel_manifest}: expected manifest version "
            f"{args.expected_version}, got {actual_version}."
        )
        raise RuntimeError(msg)

    if (
        old_manifest is None
        or old_manifest.entries != new_manifest.entries
        or int(old_manifest.version) != actual_version
    ):
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(str(new_manifest), encoding="utf-8")
        print(f"Updated {rel_manifest} ({len(new_manifest.entries)} files, version {actual_version}).")
    else:
        print(f"Manifest {rel_manifest} is unchanged; exiting.")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        update_manifest(args)
    except RuntimeError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
