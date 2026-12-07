# Phase 13 browser regression

The final Playwright run used API port 8001, UI port 5174, the healthy local Mongo container, a unique `solar_inspect_playwright_<run-id>` database, and a unique temporary upload directory. It uploaded the existing RGB and thermal PNG fixtures through browser form fields; both upload HTTP responses were 200. Analysis reached `PARTIALLY_COMPLETED`; all three model roles reported `MODEL_UNAVAILABLE`. The UI explicitly showed unavailable model status and zero findings/panels, not fabricated detections.

The browser flow exercised project creation, upload, analysis, panel mapping, registration, incomplete report persistence, a second job, job isolation, page reload and retrieval. Assertions verified job-scoped panel/mapping/registration/report records and persistence after reload. The app health response reported MongoDB `CONNECTED` and `persistent=true`. Browser console errors: 0; page errors: 0; failed requests: 0. API and frontend requests returned expected success responses.

Artifacts from the final passing run (temporary files are retained outside the repository):

- Screenshot: `C:\Users\kavin\AppData\Local\Temp\solar-inspect-playwright-results-dd054ac2-111b-449b-8651-10bdf24ca3ef\inspection-workflow-browse-08089-plete-report-persist-by-job\phase13-model-unavailable.png`
- Trace: same directory, `trace.zip`
- Browser/HTTP evidence: same directory, `phase13-browser-evidence.json`

The screenshot was inspected and shows the degraded analysis state with an explicit unavailable message. Browser validation covers software and truthful unavailability only; no model checkpoint was available, so AI browser validation is BLOCKED.
