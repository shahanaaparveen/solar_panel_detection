# Phase 10 Database Durability Report

## Migration/recovery evidence

The previous in-memory API records were captured in the external v2 recovery snapshot, schema-checked for duplicate job/result identities, orphan references, and referenced upload files, then inserted into an empty Mongo database while preserving IDs. The snapshot SHA-256 is `e9d5a95b1563695faf479a9b332d1c21c93bd82bef99cc8792281505857af24d`. All 202 referenced upload files were present under `backend/uploads` at restore time. The import was insert-only; the old snapshot v1 was malformed and not used.

## Restart checks

1. Mongo restart: container became healthy; backend health continued to report `CONNECTED` and `persistent=true`.
2. Backend restart: verified project `6b119497abbba54ddc054d09`, RGB upload metadata (1 RGB, 0 thermal), jobs `663f7e1a3b8e448ab94f13179783340b` and `07f72c28ee5b49d08e1722d1893ccada`, and reports `6b11949eabbba54ddc054d0c` / `6b1194a3abbba54ddc054d0e` through API/UI. Both reports remained `DRAFT_INCOMPLETE` and both jobs remained `PARTIALLY_COMPLETED`.
3. Mongo collection counts after the three browser runs and restarts: 6 projects, 205 images, 11 jobs, 210 detection rows, 110 panel rows, 10 reports, and 320 model runs.

## Workflows exercised

Project creation, image upload metadata and file storage, job creation, explicit unavailable-model inference records, panel mapping snapshot, report creation, reload, job isolation, and aggregation/report views were exercised. No genuine findings were emitted when models were unavailable; counts of zero are accompanied by incomplete status and warnings. Registration and cross-modal association code paths were not demonstrated with paired usable RGB/thermal inputs, so their production persistence is not claimed by this browser evidence. Existing database records in these collections were preserved, but that alone is not a fresh end-to-end verification of those operations.

Evidence artifacts are external under `D:\SolarInspectTraining\reports\phase10\` and are summarized in [browser QA](phase10_browser_qa_report.md).

The browser run JSON contains a legacy free-text `databasePersistence` summary that says the runtime was in-memory. That text conflicts with the same JSON's sampled health object (`CONNECTED`, `persistent=true`), the active Mongo-backed backend, and post-run collection queries. Treat the free-text field as stale harness metadata; runtime samples and direct DB queries are the persistence evidence.
