import json
from http.client import IncompleteRead

import pytest

from backend.training.resume_pvis10k_download import (
    DEFAULT_ROOT,
    fetch_range,
    resolve_download_root,
    select_station_rows,
)


class _FakeResponse:
    status = 206

    def __init__(self, start, end, total, reads):
        self.headers = {"Content-Range": f"bytes {start}-{end}/{total}",
                        "Content-Length": str(end - start + 1)}
        self.reads = iter(reads)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _size):
        value = next(self.reads)
        if isinstance(value, BaseException):
            raise value
        return value


def test_range_downloader_resumes_after_http_incomplete_read(tmp_path, monkeypatch):
    row = {"archive": "PVDataset_test_777.zip", "station_id": "777", "zip_bytes": "10"}
    calls = []

    def fake_open(request, timeout):
        calls.append((request.get_header("Range"), timeout))
        start = int(request.get_header("Range").split("=")[1].split("-")[0])
        if len(calls) == 1:
            return _FakeResponse(start, 9, 10, [IncompleteRead(b"abcd", 6)])
        return _FakeResponse(start, 9, 10, [b"efghij", b""])

    monkeypatch.setattr("backend.training.resume_pvis10k_download.time.sleep", lambda _delay: None)
    log = tmp_path / "logs" / "777.jsonl"
    path = fetch_range(row, 0, 9, parts_dir=tmp_path / "parts", chunk_size=8,
                       max_attempts=3, timeout=10, log_path=log, urlopen=fake_open)
    assert path.read_bytes() == b"abcdefghij"
    assert calls == [("bytes=0-9", 10), ("bytes=4-9", 10)]
    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [event["result"] for event in events] == ["RETRY", "RANGE_COMPLETE"]
    assert events[0]["part_bytes"] == 4
    assert events[1]["part_bytes"] == 10


def test_range_downloader_preserves_complete_chunks_and_rejects_overlong(tmp_path):
    row = {"archive": "PVDataset_test_777.zip", "station_id": "777", "zip_bytes": "10"}
    parts = tmp_path / "parts"
    parts.mkdir()
    complete = parts / "000000000000-000000000009.part"
    complete.write_bytes(b"0123456789")
    result = fetch_range(row, 0, 9, parts_dir=parts, chunk_size=8, max_attempts=1,
                         timeout=10, log_path=tmp_path / "log.jsonl",
                         urlopen=lambda *_a, **_k: pytest.fail("complete range must not be fetched"))
    assert result == complete
    complete.write_bytes(b"0123456789x")
    with pytest.raises(RuntimeError, match="longer"):
        fetch_range(row, 0, 9, parts_dir=parts, chunk_size=8, max_attempts=1,
                    timeout=10, log_path=tmp_path / "log.jsonl",
                    urlopen=lambda *_a, **_k: pytest.fail("invalid range must be preserved"))
    assert complete.read_bytes() == b"0123456789x"


def test_station_selection_keeps_train_and_test_partitions_separate():
    rows = [
        {"split": "train", "station_id": "009"},
        {"split": "train", "station_id": "010"},
        {"split": "test", "station_id": "004"},
        {"split": "test", "station_id": "024"},
    ]
    assert [row["station_id"] for row in select_station_rows(rows, "train", ["010"])] == ["010"]
    assert [row["station_id"] for row in select_station_rows(rows, "test")] == ["004"]
    with pytest.raises(ValueError, match="outside the official train split"):
        select_station_rows(rows, "train", ["004"])
    with pytest.raises(ValueError, match="outside the official test split"):
        select_station_rows(rows, "test", ["024"])


def test_training_download_requires_root_outside_held_out_tree(tmp_path):
    with pytest.raises(ValueError, match="explicit"):
        resolve_download_root("train", None)
    with pytest.raises(ValueError, match="outside and separate"):
        resolve_download_root("train", DEFAULT_ROOT / "train")
    selected = resolve_download_root("train", tmp_path / "official_train")
    assert selected == tmp_path / "official_train"
