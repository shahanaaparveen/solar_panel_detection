# Final test data acquisition report (Phase 5)

**Snapshot:** 2026-12-01, Asia/Kolkata  
**Source:** PVIS-10K v1.0.0, Zenodo DOI `10.5281/zenodo.23886365`, publisher `archive_manifest.csv`  
**Policy:** station 024 remains diagnostic-only because it was previously evaluated. The untouched official test set here is stations 004, 005, 006, 013, 022, 028, 030, 031 and 032.

## Publisher manifest

| Station | City / role | Images | Instances | Archive bytes | Publisher SHA-256 |
|---|---|---:|---:|---:|---|
| 004 | ShaoXing / cross-city | 610 | 332,965 | 2,128,535,484 | `abd92b6319d590444bf907e84a17c3c9fce8508e19fb8c5767bd67a747c9fc45` |
| 005 | ShaoXing / cross-city | 798 | 219,898 | 2,152,876,982 | `2fce669e92672f8312549de38681edc14b8166bb38054bc02000e303eb04bc78` |
| 006 | ShaoXing / cross-city | 498 | 543,825 | 1,592,789,578 | `289ffba5dd9d96884c8dee4d71aa0c999b37a71e0e5fd788e3e647f986bddbaa` |
| 013 | NingBo / within-city | 1,228 | 211,354 | 4,320,522,138 | `e5dce0a6606b5f439006caac2893cf64a4bd048115ecc9324afec3c5363464bc` |
| 022 | NingBo / within-city | 217 | 111,451 | 780,542,245 | `70b915a900645b77c2e9275d544bf7b52601829aec6253bf571f0bff9dcb395d` |
| 028 | NingBo / within-city | 190 | 4,376 | 562,145,989 | `efc13ae7d78b3c41c9959100dddd35e5eb67e9c23e5331105cc941d4ae92457c` |
| 030 | NingBo / within-city | 105 | 11,839 | 381,816,441 | `4759d9ff158034cd78b645f13781f963dc17ccf60eeb541222446ff522fd9066` |
| 031 | ShenZhen / cross-city | 454 | 117,503 | 1,652,371,899 | `0542dd4bcef1c5332478b6f8950eebdadd9d16d757ec2a02888b6a1c3d576f52` |
| 032 | NingBo / within-city | 615 | 364,157 | 1,954,758,338 | `e246a73a3b8e645fa0f1ac15f55865be300b5287eb9360bb2e51210f509cb7f4` |
| **Total** | 9 stations | **4,715** | **1,917,368** | **15,526,353,094** | — |

## Observed acquisition state

At the latest snapshot, 22 complete 64 MiB ranges (1,476,395,008 bytes) were present: station 004 4/32 ranges, 005 8/33, 006 4/24, 013 6/65, and 0 for the remaining five stations. No archive had a completed publisher SHA-256 verification, ZIP CRC check, or verified extraction. These are partial-transfer counts, not usable test data. The current downloader records HTTP range/length failures at runtime but does not persist retry history; retry counts are therefore **unknown**, not zero.

The downloader remains active under external training paths, separate from the repository. The read-only inspector writes `D:\SolarInspectTraining\reports\download_progress_phase5.json`; it does not modify, restart, or cancel the transfer. A full archive is acceptable only after exact byte count and publisher SHA-256 match, `ZipFile.testzip()` returns no bad member, exactly one station COCO manifest is found, image references resolve, and extraction counts match the publisher manifest.

## Reproduction commands

```powershell
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' `
  backend\training\inspect_pvis10k_download.py `
  --publisher-manifest 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv' `
  --download-root 'D:\SolarInspectData\phase4_2026-12-01\official_test' `
  --output 'D:\SolarInspectTraining\reports\download_progress_phase5.json'
```

The downloader's resumable range parts live under `D:\SolarInspectData\phase4_2026-12-01\official_test\archives`; extracted stations, if verified, go under `...\official_test\test`. Do not evaluate, tune thresholds on, or aggregate any partial station result. Station 024 must be excluded from a final independent evaluation.
