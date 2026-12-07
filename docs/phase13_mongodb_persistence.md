# Phase 13 MongoDB persistence

Existing collections and unique indexes remain the persistence layer: `analysis_jobs`, `images`, `detections`, `panel_detections`, `findings`, `model_runs`, `panel_mappings`, registrations, projects and reports. Panel results are keyed by project/image/job, and model runs preserve job/project/image/role/model/checkpoint metadata. Phase 13 adds `modelFramework` to model-run records; panel records carry framework and checkpoint provenance with normalized geometry.

Mongo integration was exercised by the Playwright app against the running local MongoDB container using a unique per-run database and temporary upload path. The test verified saved panels, mappings, registrations and incomplete reports remain associated with their job across a second analysis and browser reload. Per-run test data and upload files were removed by the isolated teardown; the existing application database and upload directory were not targeted.

No real trained-model prediction was persisted. The result is persistence-contract evidence, not real AI integration evidence.
