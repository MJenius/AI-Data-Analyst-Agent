"""Verify canonical artifact hashes and external dependency descriptors."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from generate_manifest import ROOT, artifact_metadata


def repository_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes repository: {relative}")
    return path


def verify(root: Path) -> list[str]:
    manifest = json.loads((root / "docs/research_paper/ARTIFACT_MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("hash_policy") != "utf8-lf-for-text-raw-bytes-for-binary":
        raise ValueError("Unsupported manifest hash policy")
    tracked = manifest["tracked_repository_artifacts"]
    external = manifest["external_data_artifacts"]
    if not tracked or not external:
        raise ValueError("Manifest must contain tracked artifacts and external descriptors")
    errors = []
    for relative, expected in tracked.items():
        path = repository_path(root, relative)
        if not path.is_file():
            errors.append(f"Missing artifact: {relative}")
            continue
        actual = artifact_metadata(path)
        for key in ("sha256", "size_bytes"):
            if actual[key] != expected[key]:
                errors.append(f"{relative}: {key} mismatch: {actual[key]} != {expected[key]}")
    for relative, descriptor in external.items():
        for key in ("build_script", "schema_file"):
            dependency = descriptor[key]
            if dependency not in tracked or not repository_path(root, dependency).is_file():
                errors.append(f"{relative}: missing tracked dependency {dependency}")
    if not errors:
        print(f"Verified {len(tracked)} tracked artifacts and {len(external)} external descriptor(s)")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        errors = verify(args.root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors = [str(exc)]
    for error in errors:
        print(f"ERROR: {error}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
