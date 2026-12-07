# Phase 10 Browser QA Report

Three Chromium workflows (`run_a`, `run_b`, `run_c`) ran against the existing frontend and persistent Mongo-backed API. Each created a project, uploaded a real PVIS-10K training-side RGB image through the browser/network, triggered analysis, inspected the model-unavailable state, ran mapping, saved an incomplete report, reloaded the project/report, and created a second job to check job isolation. The test image was `D:\SolarInspectData\phase7_2026-12-01\official_train\train\009\images\DJI_20250724103227_0034_V.jpg`; it is from training data and was not a held-out evaluation image. No genuine thermal sample was supplied.

All three run artifacts record HTTP upload 200, analysis accepted 202, mapping 200, report save 200; first job `PARTIALLY_COMPLETED`; report `DRAFT_INCOMPLETE`; `jobIsolation=true`; zero console errors, page errors, failed requests, or HTTP errors. The UI explicitly says results are unavailable and warns that zero detections are not a healthy finding.

The JSON reports contain a stale free-text field claiming in-memory persistence. Their structured runtime sample instead records Mongo `CONNECTED`/`persistent=true`; Mongo collection queries and backend-restart retrieval independently confirm persistence. The stale text is documented as a harness metadata defect and is not used as persistence evidence.

Run A IDs: project `6b119497abbba54ddc054d09`; jobs `663f7e1a3b8e448ab94f13179783340b` and `07f72c28ee5b49d08e1722d1893ccada`.

After backend restart, a separate browser run loaded the persisted analysis and reports. It found the two job IDs and two `DRAFT_INCOMPLETE` reports; console/page/network/HTTP error arrays were empty. Screenshots show the degraded analysis warning and persisted Reports view.

Evidence root: `D:\SolarInspectTraining\reports\phase10\`. Each `run_[a-c]` directory contains a JSON report, network and console captures, screenshots, Playwright trace ZIP, and video. `restart_verification_retry` contains the post-restart JSON, screenshots, trace, and video. The initial post-restart harness attempt had an ambiguous text selector for `DRAFT_INCOMPLETE`; the selector was corrected to exact matching and the rerun passed. This was a test-harness issue, not an application failure.

Thermal upload, paired thermal/RGB registration, and real finding association remain unverified because no appropriate thermal input was supplied. This report does not claim AI accuracy.
