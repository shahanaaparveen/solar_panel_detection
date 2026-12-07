import hashlib
import json
import zipfile

from backend.training.verify_pvis10k_archives import verify_station


def _archive_fixture(tmp_path, split="test"):
    station = "777"
    archive_name = f"PVDataset_{split}_{station}.zip"
    archive_root = tmp_path / "archives"
    archive_root.mkdir()
    archive_path = archive_root / archive_name
    image_data = b"synthetic-image-bytes-for-verifier-test"
    coco = {
        "images": [{"id": 1, "file_name": "fixture.jpg", "width": 20, "height": 10}],
        "annotations": [{"id": 1, "image_id": 1, "category_id": 1,
                         "bbox": [1, 1, 5, 4], "area": 20,
                         "segmentation": [[1, 1, 6, 1, 6, 5, 1, 5]]}],
        "categories": [{"id": 1, "name": "solar_panel"}],
    }
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{split}/{station}/instances.json", json.dumps(coco))
        archive.writestr(f"{split}/{station}/images/fixture.jpg", image_data)
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive_path) as archive:
        uncompressed = sum(info.file_size for info in archive.infolist() if not info.is_dir())
    row = {
        "station_id": station, "archive": archive_name, "split": split, "city": "fixture",
        "evaluation_role": "synthetic-test", "zip_bytes": str(archive_path.stat().st_size),
        "sha256": digest, "image_count": "1", "instance_count": "1", "file_count": "2",
        "uncompressed_bytes": str(uncompressed),
    }
    part_dir = archive_root / station
    part_dir.mkdir()
    content = archive_path.read_bytes()
    chunk_size = 11
    for start in range(0, len(content), chunk_size):
        end = min(start + chunk_size, len(content)) - 1
        (part_dir / f"{start:012d}-{end:012d}.part").write_bytes(content[start:end + 1])
    return row, archive_path, chunk_size


def test_archive_verification_and_extraction_are_idempotent(tmp_path):
    row, _archive_path, chunk_size = _archive_fixture(tmp_path)
    first = verify_station(row, tmp_path, dataset_version="fixture-v1", chunk_size=chunk_size, extract=True)
    assert first["archive_state"] == "EXTRACTION_COMPLETE"
    assert first["state_history"] == ["DOWNLOAD_IN_PROGRESS", "DOWNLOAD_COMPLETE", "SHA256_VERIFIED",
                                      "ARCHIVE_VALID", "CONTENT_VERIFIED", "EXTRACTION_COMPLETE"]
    target = tmp_path / row["split"] / row["station_id"] / "images" / "fixture.jpg"
    assert target.read_bytes() == b"synthetic-image-bytes-for-verifier-test"
    second = verify_station(row, tmp_path, dataset_version="fixture-v1", chunk_size=chunk_size, extract=True)
    assert second["archive_state"] == "EXTRACTION_COMPLETE"
    assert second["extraction_state"] == "EXTRACTION_COMPLETE"


def test_verifier_rejects_checksum_mismatch_before_zip_or_extraction(tmp_path):
    row, _archive_path, chunk_size = _archive_fixture(tmp_path)
    row["sha256"] = "0" * 64
    result = verify_station(row, tmp_path, dataset_version="fixture-v1", chunk_size=chunk_size, extract=True)
    assert result["archive_state"] == "FAILED"
    assert "SHA-256 mismatch" in result["failure_reason"]
    assert not (tmp_path / row["split"] / row["station_id"]).exists()


def test_invalid_existing_extraction_is_preserved_without_overwrite(tmp_path):
    row, _archive_path, chunk_size = _archive_fixture(tmp_path)
    target = tmp_path / row["split"] / row["station_id"]
    (target / "images").mkdir(parents=True)
    old_file = target / "images" / "fixture.jpg"
    old_file.write_bytes(b"existing-user-data")
    result = verify_station(row, tmp_path, dataset_version="fixture-v1", chunk_size=chunk_size, extract=True)
    assert result["archive_state"] == "CONTENT_VERIFIED"
    assert result["extraction_state"] == "FAILED"
    assert old_file.read_bytes() == b"existing-user-data"


def test_training_archive_verification_preserves_train_station_prefix(tmp_path):
    row, _archive_path, chunk_size = _archive_fixture(tmp_path, split="train")
    result = verify_station(row, tmp_path, dataset_version="fixture-v1", chunk_size=chunk_size, extract=True)
    assert result["archive_state"] == "EXTRACTION_COMPLETE"
    assert result["extraction_root"] == str(tmp_path / "train" / row["station_id"])
    target = tmp_path / "train" / row["station_id"] / "images" / "fixture.jpg"
    assert target.read_bytes() == b"synthetic-image-bytes-for-verifier-test"
    assert (tmp_path / "manifests" / "train_777.extraction.json").is_file()


def test_existing_final_archive_verifies_without_download_range_parts(tmp_path):
    row, _archive_path, _chunk_size = _archive_fixture(tmp_path, split="train")
    for part in (tmp_path / "archives" / row["station_id"]).glob("*.part"):
        part.unlink()

    result = verify_station(row, tmp_path, dataset_version="fixture-v1",
                            chunk_size=64 * 1024 * 1024, extract=True)

    assert result["incomplete_range_count"] > 0
    assert result["archive_state"] == "EXTRACTION_COMPLETE"
    assert result["actual_archive_sha256"] == row["sha256"]
