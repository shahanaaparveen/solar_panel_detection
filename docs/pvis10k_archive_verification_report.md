# PVIS-10K archive verification report (Phase 6)

**Source:** publisher archive manifest from PVIS-10K v1.0.0 (CC BY 4.0).  
**Independent-test policy:** stations 004/005/006/013/022/028/030/031/032 are the final nine; 024 remains diagnostic-only.

## Latest observed state

The original downloader PID 13084 exited on its own after an `IncompleteRead`. Its existing partial ranges were preserved. One append-only range-resume process is now active (launcher PID 31932, Python child PID 24084); it was not stopped or competed with. The verifier is a separate idempotent read/verify/extract command. At the latest full verification pass, stations **013, 022, 028, 030, 031 and 032** were in `EXTRACTION_COMPLETE`: each whole archive matched its exact expected byte count and publisher SHA-256, ZIP CRC passed, station identity and COCO/image references passed, and publisher image/annotation/file/uncompressed-size counts matched. Existing downloader-created extraction trees were hashed against every ZIP member; sidecar manifests were written externally. Existing trees were preserved in place.

The remaining three stations were `DOWNLOAD_IN_PROGRESS` at that pass. Their partial complete-range counts, missing ranges, expected hashes/sizes and local paths are recorded per station in `D:\SolarInspectTraining\reports\archive_verification_phase6.json`. Retry attempts for the resumed ranges are appended to `D:\SolarInspectData\phase4_2026-12-01\official_test\logs\<station>.download.jsonl`. No final model evaluation has used any of these archives.

### Per-archive inventory at the latest range-only snapshot

Range counts and bytes below are the newer transfer snapshot; the state column is from the latest full verification pass.

| Station | Archive | Expected bytes | Publisher SHA-256 | Complete ranges | Completed bytes | State |
|---|---|---:|---|---:|---:|---|
| 004 | `PVDataset_test_004.zip` | 2,128,535,484 | `abd92b6319d590444bf907e84a17c3c9fce8508e19fb8c5767bd67a747c9fc45` | 11/32 | 738,197,504 | DOWNLOAD_IN_PROGRESS |
| 005 | `PVDataset_test_005.zip` | 2,152,876,982 | `2fce669e92672f8312549de38681edc14b8166bb38054bc02000e303eb04bc78` | 18/33 | 1,207,959,552 | DOWNLOAD_IN_PROGRESS |
| 006 | `PVDataset_test_006.zip` | 1,592,789,578 | `289ffba5dd9d96884c8dee4d71aa0c999b37a71e0e5fd788e3e647f986bddbaa` | 12/24 | 805,306,368 | DOWNLOAD_IN_PROGRESS |
| 013 | `PVDataset_test_013.zip` | 4,320,522,138 | `e5dce0a6606b5f439006caac2893cf64a4bd048115ecc9324afec3c5363464bc` | 65/65 | 4,320,522,138 | EXTRACTION_COMPLETE |
| 022 | `PVDataset_test_022.zip` | 780,542,245 | `70b915a900645b77c2e9275d544bf7b52601829aec6253bf571f0bff9dcb395d` | 12/12 | 780,542,245 | EXTRACTION_COMPLETE |
| 028 | `PVDataset_test_028.zip` | 562,145,989 | `efc13ae7d78b3c41c9959100dddd35e5eb67e9c23e5331105cc941d4ae92457c` | 9/9 | 562,145,989 | EXTRACTION_COMPLETE |
| 030 | `PVDataset_test_030.zip` | 381,816,441 | `4759d9ff158034cd78b645f13781f963dc17ccf60eeb541222446ff522fd9066` | 6/6 | 381,816,441 | EXTRACTION_COMPLETE |
| 031 | `PVDataset_test_031.zip` | 1,652,371,899 | `0542dd4bcef1c5332478b6f8950eebdadd9d16d757ec2a02888b6a1c3d576f52` | 25/25 | 1,652,371,899 | EXTRACTION_COMPLETE |
| 032 | `PVDataset_test_032.zip` | 1,954,752,338 | `e246a73a3b8e645fa0f1ac15f55865be300b5287eb9360bb2e51210f509cb7f4` | 30/30 | 1,954,752,338 | EXTRACTION_COMPLETE |

At the latest ranges-only snapshot there were **188 complete ranges and 48 incomplete ranges**, totaling **12,403,614,474 bytes** across the identified archives. Expected range total is 236. Counts per station are retained above; full archive paths are `D:\SolarInspectData\phase4_2026-12-01\official_test\archives\<archive>`; parts are `...\archives\<station>\<start>-<end>.part`; station extraction roots are `...\test\<station>`. Exact missing byte intervals are in the external JSON so they remain machine-readable. Ranges-only totals are transfer progress, not verification evidence.

## Verification states

The tool records the highest successful state and `state_history`: `DOWNLOAD_IN_PROGRESS` → `DOWNLOAD_COMPLETE` → `SHA256_VERIFIED` → `ARCHIVE_VALID` → `CONTENT_VERIFIED` → `EXTRACTION_COMPLETE`; any failed check stops advancement as `FAILED`. A complete byte count alone never produces a verified state. Content verification requires one exact `test/<station>/instances.json`, exclusively station-prefixed paths, exact image membership, valid annotation image IDs, and publisher counts including uncompressed bytes. Every extracted file gets SHA-256, original archive-relative path, archive/station/dataset version and its extracted path in a sidecar JSON manifest under `.../manifests/<station>.extraction.json`.

The downloader had already extracted verified stations under nested paths such as `test/022/test/022/...`. The verification tool recognized these layouts by full file-by-file hash, recorded them in sidecars and left the files where they were. New extractions use a station-specific destination and are staged before publication. A pre-existing destination that does not match the archive is preserved and flagged; it is never overwritten.

## Commands

```powershell
# Fast range inventory only; explicitly skips archive and extraction hashing.
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' backend\training\inspect_pvis10k_download.py `
  --publisher-manifest 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv' `
  --download-root 'D:\SolarInspectData\phase4_2026-12-01\official_test' `
  --ranges-only `
  --output 'D:\SolarInspectData\phase4_2026-12-01\download_progress_phase6_latest.json'

# Full nine-station verification; extraction occurs only after all checks pass.
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' backend\training\verify_pvis10k_archives.py `
  --publisher-manifest 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv' `
  --download-root 'D:\SolarInspectData\phase4_2026-12-01\official_test' `
  --output 'D:\SolarInspectTraining\reports\archive_verification_phase6.json'
```

The synthetic verifier tests exercise full success/idempotence, checksum failure before extraction, and protection of an existing mismatched destination. They are not source-station verification evidence. The final independent test set remains unavailable until all nine archives pass and are assembled in the exact directory layout required by the official evaluator.
