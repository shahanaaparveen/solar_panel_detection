# Phase 9 Runtime Error Register

| ID | Severity | Observation | Root cause | Action / retest | Status |
|---|---|---|---|---|---|
| QA-01 | Low | First Playwright attempt timed out waiting for `1 thermal · 1 RGB selected` after selecting only an RGB file. | Automation assertion described a thermal+RGB selection while the actual intended RGB-only UI correctly displayed `0 thermal · 1 RGB selected`. | Corrected the assertion in an isolated retry script; repeated the full browser flow twice. Both passed with 0 browser/network/API errors. | RESOLVED |
| INFRA-01 | High | Health reports `IN_MEMORY_DEVELOPMENT`; Docker MongoDB cannot be reached. | Docker engine named pipe is absent/unavailable and no local MongoDB service is available. | Left running app untouched. Same-process reload works, but durability across backend restart is unverified. | BLOCKED: local infrastructure |
| MODEL-01 | High | Panel, RGB defect, and thermal defect roles all report `MODEL_UNAVAILABLE`. | No configured/verified model manifest or checkpoint is present in runtime. | UI and API expose explicit unavailable/degraded states; zero synthetic detections were produced. | BLOCKED: ML assets |
| DATA-01 | Medium | Thermal inference and RGB/thermal registration/association cannot be demonstrated. | A genuine thermal example/calibrated pair was not available for this run; RGB-only case was exercised. | UI shows no thermal images; no pair or findings were invented. | BLOCKED: input data |
| CROP-01 | Medium | Current crop-container progress cannot be confirmed. | Docker API connection failed; saved monitor JSON is stale and log tail is not a live process check. | Did not restart or stop the existing crop job. Recheck when Docker daemon is reachable. | BLOCKED: Docker access |

No unexpected application console exceptions, page errors, failed requests, or HTTP errors occurred in either complete run. No application code repair was indicated by the browser runs. Full evidence is under `D:\SolarInspectTraining\reports\phase9\`.
