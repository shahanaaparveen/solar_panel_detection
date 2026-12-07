import json

import pytest

from backend.training.enrich_pvis10k_split_manifest import enrich


def _inputs(tmp_path):
    source = tmp_path / "009" / "images" / "one.jpg"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"source-image")
    split = tmp_path / "split.jsonl"
    split.write_text(json.dumps({
        "source_station": "009", "source_image_id": 7,
        "source_file_name": "one.jpg", "development_assignment": "development_fit",
        "source_annotation_count": 3,
    }) + "\n", encoding="utf-8")
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({
        "issue_count": 0, "phash_method": "64-bit test hash", "images": [{
            "station_id": "009", "image_id": 7, "file_name": "one.jpg",
            "path": str(source), "bytes": source.stat().st_size,
            "sha256": "a" * 64, "phash64": "0000000000000001",
        }],
    }), encoding="utf-8")
    return split, audit


def test_enrich_manifest_joins_hashes_and_preserves_split(tmp_path):
    split, audit = _inputs(tmp_path)
    output, summary = tmp_path / "v2.jsonl", tmp_path / "summary.json"

    report = enrich(split, audit, output, summary, expected_count=1, expected_stations={"009"})

    row = json.loads(output.read_text().strip())
    assert row["sha256"] == "a" * 64
    assert row["phash64"] == "0000000000000001"
    assert row["development_assignment"] == "development_fit"
    assert report["record_count"] == 1


def test_enrich_refuses_inventory_mismatch_or_audit_issues(tmp_path):
    split, audit = _inputs(tmp_path)
    d = json.loads(audit.read_text())
    d["issue_count"] = 1
    audit.write_text(json.dumps(d), encoding="utf-8")

    with pytest.raises(ValueError, match="has issues"):
        enrich(split, audit, tmp_path / "v2.jsonl", tmp_path / "summary.json",
               expected_count=1, expected_stations={"009"})
