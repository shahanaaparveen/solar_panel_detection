# Phase 10 Runtime Inventory

Evidence captured 2026-12-03 (local time, Asia/Kolkata). The existing workspace was inspected in place; no reset, cleanup, commit, or push was performed.

| Component | Observed state | Evidence |
|---|---|---|
| Frontend | Running at `http://127.0.0.1:5173/`, HTTP 200 | `Invoke-WebRequest http://127.0.0.1:5173/` |
| Backend | Running at `http://127.0.0.1:8000`; `/api/health` returns ALIVE | `Invoke-RestMethod http://127.0.0.1:8000/api/health` |
| MongoDB | `solar-inspect-mongodb`, healthy, MongoDB 7.0 | `docker ps -a`; `docker inspect solar-inspect-mongodb` |
| Persistence | `CONNECTED`, `persistent=true`; named volume `solar_panel_detection_solar_inspect_mongo_data` mounted at `/data/db` | health response and Docker mounts |
| Auth | `DISABLED_DEVELOPMENT`; runtime bound to loopback | health response and backend launch configuration |
| Analysis | `DEGRADED`; all three model roles unavailable | health/readiness endpoints |
| Crop preprocessing | No active crop container/process found; station 012 output is partial | process inventory, `docker ps -a`, crop log |

At the end of verification MongoDB held 6 projects, 205 images, 11 analysis jobs, 210 detections, 110 panel-result records, 10 reports, and 320 model-run records. These are counts, not claims of successful AI detections; unavailable-model results are persisted explicitly.

The workspace is on `feature/solar-inspect-release-integration`. Numerous pre-existing modified and untracked files remain; Phase 10 documents were added without replacing them.
