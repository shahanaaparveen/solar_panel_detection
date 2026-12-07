# Phase 10 Docker and MongoDB Recovery

## Recovery performed

Docker Desktop was started, and the existing `solar-inspect-mongodb` container became healthy. Before changing the backend from its in-memory process, its API-visible records were exported to `D:\SolarInspectTraining\reports\phase10\in_memory_recovery_snapshot_v2.json`. The v2 snapshot was validated and restored insert-only into the initially empty `solar_inspect` database, preserving identifiers. The earlier malformed v1 snapshot was not imported.

MongoDB uses the existing named volume `solar_panel_detection_solar_inspect_mongo_data` at `/data/db`. The backend was then started with `MONGO_URI=mongodb://127.0.0.1:27017`, `DB_NAME=solar_inspect`, and `ALLOW_IN_MEMORY_DEVELOPMENT=false`, bound to `127.0.0.1:8000`. No Mongo data directory or Docker volume was deleted or recreated.

## Restart durability

The Mongo container was restarted and returned healthy. The backend health endpoint remained `CONNECTED`, `persistent=true`. Later, the backend process was restarted; the Phase 10 Run A project, uploaded RGB metadata, both jobs, and both incomplete reports were retrievable through the API and browser after restart.

Post-restart Mongo query (`docker exec solar-inspect-mongodb mongosh --quiet --eval ...`) returned `ping:1` and counts: projects 6, images 205, jobs 11, detections 210, panels 110, reports 10, modelRuns 320. No fallback to in-memory mode was observed.

## Limits

This is a local development MongoDB container bound to loopback. MongoDB authentication, TLS, backup scheduling, restore drills, and production availability/failover were not configured or tested. See [Phase 10 acceptance](phase10_acceptance_report.md).
