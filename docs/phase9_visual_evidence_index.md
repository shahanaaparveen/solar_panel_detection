# Phase 9 Visual Evidence Index

All browser evidence is external to the Git working tree under `D:\SolarInspectTraining\reports\phase9\`.

## Full browser cycles

- `retry_1/screenshots/`: initial load, dashboard, existing test project, upload screen, RGB selected, upload complete, processing, degraded analysis, mapping, mapping result, defect summary, report preview, saved report, restored inspection, restored report, and failure screenshot from the initial harness attempt.
- `retry_1/videos/phase9_browser_workflow.webm`
- `retry_1/traces/phase9_browser_workflow.zip`
- `retry_1/reports/phase9_browser_report.html`
- `retry_1/end_to_end_report.json`
- `retry_2/screenshots/`: same workflow stages for the second independently created test project.
- `retry_2/screenshots/responsive_1024x768.png`
- `retry_2/screenshots/responsive_768x1024.png`
- `retry_2/videos/phase9_browser_workflow.webm`
- `retry_2/traces/phase9_browser_workflow.zip`
- `retry_2/reports/phase9_browser_report.html`
- `retry_2/end_to_end_report.json`

## Inspected screens

The degraded analysis, panel mapping, and saved incomplete report images from `retry_1` were opened and visually inspected. Dashboard screenshots at desktop/tablet sizes were also opened and inspected. The mapping screen clearly states that `panel_detection` weights are unavailable and displays no panel geometry. The report marks itself `DRAFT_INCOMPLETE` and warns that absence of detections must not be read as healthy. The tablet dashboard table wraps long values and remains usable in the captured viewport.

Console output: `retry_1/console/browser_console.json`, `retry_2/console/browser_console.json`.  
Network output: `retry_1/network/network_requests.json`, `retry_2/network/network_requests.json`.  
Record snapshot: each run's `database_evidence/api_record_evidence.json`.
