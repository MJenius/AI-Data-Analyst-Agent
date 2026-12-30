"""Manifest must tolerate only text newline checkout differences, not tampering."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


VERIFIER = Path(__file__).resolve().parents[1] / "evaluation" / "verify_manifest.py"


def test_manifest_rejects_tampering_but_accepts_line_endings(tmp_path):
    text = tmp_path / "schema.sql"
    binary = tmp_path / "figure.png"
    text.write_bytes(b"SELECT 1;\r\n")
    binary.write_bytes(b"binary\r\n")
    def metadata(data):
        return {"sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data)}
    manifest = {
        "hash_policy": "utf8-lf-for-text-raw-bytes-for-binary",
        "tracked_repository_artifacts": {
            "schema.sql": metadata(b"SELECT 1;\n"),
            "figure.png": metadata(b"binary\r\n")
        },
        "external_data_artifacts": {
            "db": {"build_script": "schema.sql", "schema_file": "schema.sql"}
        },
    }
    path = tmp_path / "docs/research_paper/ARTIFACT_MANIFEST.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    def run():
        return subprocess.run([sys.executable, str(VERIFIER), "--root", str(tmp_path)], capture_output=True, text=True)
    assert run().returncode == 0
    text.write_bytes(b"SELECT 2;\r\n")
    assert run().returncode == 1
    text.write_bytes(b"SELECT 1;\n")
    binary.write_bytes(b"binary\n")
    assert run().returncode == 1
    binary.unlink()
    assert run().returncode == 1
