# Phase 8 training data acquisition

**Status: PASS; 12/12 stations independently verified and extracted.** The original training-only downloader (PID 13088 under launcher 31688) finished naturally after stations 021 and 034 completed. It was not restarted. All official training archives pass publisher size/SHA-256, ZIP CRC, station COCO structure/count/reference checks, safe extraction and per-file extracted hash verification. The data root is separate from the sealed test set: `D:\SolarInspectData\phase7_2026-12-01\official_train`.

## Verified inventory

Publisher metadata defines 12 train stations, 5,266 images, 1,578,541 annotations and 15,531,699,870 archive bytes. Each station extraction is under `D:\SolarInspectData\phase7_2026-12-01\official_train\train\<station>` with a `train_<station>.extraction.json` hash sidecar under `manifests`.

| Station | Archive | Expected / actual bytes | Publisher SHA256 / computed SHA256 | Download / checksum | ZIP / content | Extraction | Images | Annotations | Final |
|---|---|---:|---|---|---|---|---:|---:|---|
| 009 | PVDataset_train_009.zip | 201375386 / 201375386 | `f9b136c5809f37f1d714c402e642876869955598a9a4db8c3d5909a4ffa6b9fa` / `f9b136c5809f37f1d714c402e642876869955598a9a4db8c3d5909a4ffa6b9fa` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 58 | 16697 | EXTRACTED |
| 010 | PVDataset_train_010.zip | 1038587556 / 1038587556 | `3be8a17ca9ab603b81fee814a08cd7e3b10c4923e18cee9b48f9e854e4c0810d` / `3be8a17ca9ab603b81fee814a08cd7e3b10c4923e18cee9b48f9e854e4c0810d` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 369 | 110109 | EXTRACTED |
| 012 | PVDataset_train_012.zip | 3345852214 / 3345852214 | `93ec7d2104fad68bddd47ed3522e882dd856994e24a5b5ae3301f545f861e6b9` / `93ec7d2104fad68bddd47ed3522e882dd856994e24a5b5ae3301f545f861e6b9` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 979 | 450500 | EXTRACTED |
| 016 | PVDataset_train_016.zip | 910567706 / 910567706 | `3e5be951568a7347d3b463a14b220876d5ebbe2a7539ecc40bb59a035957d1c6` / `3e5be951568a7347d3b463a14b220876d5ebbe2a7539ecc40bb59a035957d1c6` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 327 | 99373 | EXTRACTED |
| 017 | PVDataset_train_017.zip | 1372120727 / 1372120727 | `4253961ae8ae47df0691ef684143820ebbb8822d570c3b0c55ec1f444f5182c9` / `4253961ae8ae47df0691ef684143820ebbb8822d570c3b0c55ec1f444f5182c9` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 508 | 80835 | EXTRACTED |
| 018 | PVDataset_train_018.zip | 576581875 / 576581875 | `37c395176357083b5a9f0eb56eac0433950b25ed2dd42a51d004e6ad9642472d` / `37c395176357083b5a9f0eb56eac0433950b25ed2dd42a51d004e6ad9642472d` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 224 | 34709 | EXTRACTED |
| 019 | PVDataset_train_019.zip | 1421676872 / 1421676872 | `93697367c6c231b5d705c36946bc95b4800b03f4e39ac303e032d26de9d30ce6` / `93697367c6c231b5d705c36946bc95b4800b03f4e39ac303e032d26de9d30ce6` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 492 | 69384 | EXTRACTED |
| 020 | PVDataset_train_020.zip | 1438822254 / 1438822254 | `74b2a020c73ba9da33517c79c838eb5b6cdd2be567f1daefaf87eb8fa893bebe` / `74b2a020c73ba9da33517c79c838eb5b6cdd2be567f1daefaf87eb8fa893bebe` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 527 | 96650 | EXTRACTED |
| 021 | PVDataset_train_021.zip | 2477423858 / 2477423858 | `45e2541ffabc748881224def0f6549924eec527c432e2ed210f17cc980d396d0` / `45e2541ffabc748881224def0f6549924eec527c432e2ed210f17cc980d396d0` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 889 | 82394 | EXTRACTED |
| 029 | PVDataset_train_029.zip | 830881450 / 830881450 | `99170f7e233563bd032146615cc89e3f2898a63eb4eb3ec9444388ab2f2fc95b` / `99170f7e233563bd032146615cc89e3f2898a63eb4eb3ec9444388ab2f2fc95b` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 289 | 41691 | EXTRACTED |
| 033 | PVDataset_train_033.zip | 392372468 / 392372468 | `85270e796868b7a242e3f10bee15c17fcb0ff937106b49d8f22d1f53b0cb43f2` / `85270e796868b7a242e3f10bee15c17fcb0ff937106b49d8f22d1f53b0cb43f2` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 142 | 18675 | EXTRACTED |
| 034 | PVDataset_train_034.zip | 1525437504 / 1525437504 | `0cdc620f9f47876cc75345c389cc7289aa7e2000f8ebd279428bdf4d956bf59a` / `0cdc620f9f47876cc75345c389cc7289aa7e2000f8ebd279428bdf4d956bf59a` | DOWNLOAD_COMPLETE / VERIFIED | PASS / CONTENT_VERIFIED | EXTRACTED | 462 | 477524 | EXTRACTED |

The [final 12-station verification manifest](D:/SolarInspectTraining/reports/phase8_training_station_manifest_final.json) records range progress, extraction paths and checksums. The [combined archive verifier report](D:/SolarInspectTraining/reports/phase8_training_archive_verification_final.json) retains station verifier evidence. Incomplete ranges were not counted as complete archives.

## Reproduction commands

```powershell
D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\verify_pvis10k_archives.py `
  --publisher-manifest D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv `
  --download-root D:\SolarInspectData\phase7_2026-12-01\official_train `
  --split train --stations 009 010 012 016 017 018 019 020 021 029 033 034 `
  --output D:\SolarInspectTraining\reports\phase8_training_archive_verification_reproduced.json

D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\build_pvis10k_training_manifest.py `
  --publisher-manifest D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv `
  --download-root D:\SolarInspectData\phase7_2026-12-01\official_train `
  --verification-report D:\SolarInspectTraining\reports\phase8_training_archive_verification_final.json `
  --output D:\SolarInspectTraining\reports\phase8_training_station_manifest_final.json
```

The source is PVIS-10K v1.0.0, DOI [10.5281/zenodo.23886365](https://doi.org/10.5281/zenodo.23886365). Dataset assets and logs remain outside Git. The nine official final test stations in `D:\SolarInspectData\phase4_2026-12-01\official_test` were not changed.
