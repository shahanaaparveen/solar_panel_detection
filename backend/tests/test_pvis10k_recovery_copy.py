import json

import pytest

from backend.training.verify_pvis10k_recovery_copies import verify_copies


def test_recovery_copy_manifest_hashes_and_matches_files(tmp_path):
    source = tmp_path / "source"
    recovery = tmp_path / "recovery"
    (source / "009" / "images").mkdir(parents=True)
    (recovery / "009" / "images").mkdir(parents=True)
    (source / "009" / "images" / "tile.jpg").write_bytes(b"same")
    (recovery / "009" / "images" / "tile.jpg").write_bytes(b"same")
    jsonl, summary = tmp_path / "audit.jsonl", tmp_path / "summary.json"

    report = verify_copies(source, recovery, ["009"], jsonl, summary, progress_every=0)

    row = json.loads(jsonl.read_text().strip())
    assert row["status"] == "MATCH"
    assert row["source_sha256"] == row["recovery_sha256"]
    assert report["mismatch_count"] == 0
    assert report["stations"]["009"]["verified_file_count"] == 1


def test_recovery_copy_manifest_reports_mismatched_file(tmp_path):
    source = tmp_path / "source"
    recovery = tmp_path / "recovery"
    (source / "009").mkdir(parents=True)
    (recovery / "009").mkdir(parents=True)
    (source / "009" / "a.json").write_text("source")
    (recovery / "009" / "a.json").write_text("changed")
    report = verify_copies(source, recovery, ["009"],
                           tmp_path / "audit.jsonl", tmp_path / "summary.json", progress_every=0)

    assert report["mismatch_count"] == 1
    assert report["mismatches"][0]["status"] == "MISSING_OR_DIFFERENT"


def test_recovery_copy_manifest_refuses_overwrite(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    jsonl, summary = tmp_path / "audit.jsonl", tmp_path / "summary.json"
    verify_copies(source, tmp_path / "recovery", [], jsonl, summary, progress_every=0)

    with pytest.raises(FileExistsError):
        verify_copies(source, tmp_path / "recovery", [], jsonl, summary, progress_every=0)
