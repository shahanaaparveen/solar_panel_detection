# Phase 10 Runtime Error Register

| Item | Observation | Resolution / disposition |
|---|---|---|
| Docker unavailable initially | Docker service was not available; Mongo container could not be reached | Started Docker Desktop; existing Mongo container became healthy |
| In-memory runtime | Existing app was using volatile storage | Captured and validated v2 API snapshot, restored into empty Mongo, then launched backend in persistent mode |
| Old crop worker absent | Historical crop container ID absent; no active crop process | Recorded as incomplete; did not overwrite partial outputs or treat stale logs as live |
| Wrong health URL probe | `/health` returned 404 | OpenAPI/source confirms correct endpoint is `/api/health`; endpoint reports ALIVE |
| Restart browser selector ambiguity | A non-exact text locator matched both report status and subtitle | Changed harness locator to exact status; post-restart run passed |
| No application browser failures | Three full workflows and post-restart verification show zero console/page/request/HTTP errors | No application error was observed in the recorded runs |
| Missing ML assets | All three model roles unavailable | Expected degraded behavior; no fake findings generated |

`git diff --check` exited zero; it emitted only Git line-ending normalization warnings for existing files.
