# Phase 11.4 station completion matrix

Source counts are from the frozen development manifest and prior source audits. Crop counts below are certified counts; a partial live inventory is explicitly not certified.

| Station | Source images | Source annotations | Crop generation | Certified tiles / crop annotations | Audit |
|---|---:|---:|---|---:|---|
| 009 | 58 | 16,697 | complete | 6,264 / 39,891 | PASS; zero issues |
| 010 | 369 | 110,109 | complete | 39,852 / 251,966 | PASS; zero issues |
| 012 | 979 | 450,500 | running; 56,852 images observed at 2026-12-04 12:02:39 IST | pending | Not run on mutable output |
| 016 | 327 | 99,373 | queued | pending | pending |
| 017 | 508 | 80,835 | queued | pending | pending |
| 018 | 224 | 34,709 | queued | pending | pending |
| 019 | 492 | 69,384 | queued | pending | pending |
| 020 | 527 | 96,650 | queued | pending | pending |
| 021 | 889 | 82,394 | queued | pending | pending |
| 029 | 289 | 41,691 | queued | pending | pending |
| 033 | 142 | 18,675 | queued | pending | pending |
| 034 | 462 | 477,524 | queued | pending | pending |
| **Total** | **5,266** | **1,578,541** | **2 complete, 1 active, 9 queued** | **46,116 certified** | **2 certified** |

Stations 009/010 remain verified from independent geometry audits and a full recovery-copy comparison (46,120 files, zero mismatches). Their per-station exclusion accounting is retained in the Phase 11.3 audit report. No output existence is treated as proof of completion; the active queue requires its explicit successful station marker and post-completion audit.
