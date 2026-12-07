# Solar Inspect Phase 9 Browser QA

## Setup

- Chromium: installed Google Chrome, headless Playwright session, 1440×1000 full workflow viewport.
- Frontend: `http://127.0.0.1:5173/`; backend API: `http://127.0.0.1:8000/api/`.
- Authentication: `DISABLED_DEVELOPMENT`; login button was used to enter the project list.
- Database: `IN_MEMORY_DEVELOPMENT`, `persistent=false`.
- Dataset: real PVIS-10K training-side RGB image from `train/009`; no held-out test station was used.

## Runs

| Run | Project ID | First job | Result | Browser errors |
|---|---|---|---|---|
| `retry_1` | `6b1130f3777117d4e1327f51` | `c14d6a42126f4a84b33a100a380dfff7` | `PARTIALLY_COMPLETED`; RGB upload, mapping, incomplete report, reload and second-job isolation passed | 0 console, 0 page, 0 failed requests, 0 HTTP errors |
| `retry_2` | `6b1132cb777117d4e1327f61` | `1224c49a73cb487e9bcd8700976702bc` | `PARTIALLY_COMPLETED`; second isolated UI cycle and second-job isolation passed | 0 console, 0 page, 0 failed requests, 0 HTTP errors |

Each first job contained one actual RGB upload. The upload endpoint returned `200`; analysis was accepted with `202`. The result indicated one processed image and one partial image, not a successful no-defect finding. The saved report was `DRAFT_INCOMPLETE`. Project, image, job, model-run, mapping, panel, and report records were available from API reads before and after page reload within the same running backend.

## Visual review

Inspected screenshots include:

- `retry_1/screenshots/*_08_analysis_partially_completed.png`: degraded status, explicit warning, no thermal data state.
- `retry_1/screenshots/*_09_mapping_screen.png`: missing panel model explained; no fabricated geometry or detections.
- `retry_1/screenshots/*_13_report_saved.png`: `DRAFT_INCOMPLETE` warning persists in report preview.
- `retry_2/screenshots/responsive_1024x768.png` and `responsive_768x1024.png`: dashboard layout remained visible; table content wraps at tablet width.

Screenshots, videos, traces, console/network logs, backend-log snapshots, JSON summaries, and HTML reports are under `D:\SolarInspectTraining\reports\phase9\retry_1\` and `retry_2\`. The initial harness failure is recorded at `D:\SolarInspectTraining\reports\phase9\end_to_end_failure.json`: its assertion expected `1 thermal · 1 RGB selected` after selecting RGB only. The UI correctly showed `0 thermal · 1 RGB selected`; the assertion was corrected and both subsequent complete runs passed. This was a harness expectation error, not an application failure.

## Limits

The browser test confirms actual browser/API behavior in the current in-memory development runtime. It does not establish database durability across process restart, thermal processing, real inference, registration quality, or defect-to-panel association.
