# Phase 11.2 dataset statistics

Source counts from the 5,266-row training-only manifest total 1,578,541 original annotations. Per-station source counts and the currently complete crop counts are:

| Station | Source images | Source annotations | Crop tiles audited | Crop annotation rows audited |
|---|---:|---:|---:|---:|
| 009 | 58 | 16,697 | 6,264 | 39,891 |
| 010 | 369 | 110,109 | 39,852 | 251,966 |
| 012 | 979 | 450,500 | 28,957 generated so far | pending |
| 016 | 327 | 99,373 | pending | pending |
| 017 | 508 | 80,835 | pending | pending |
| 018 | 224 | 34,709 | pending | pending |
| 019 | 492 | 69,384 | pending | pending |
| 020 | 527 | 96,650 | pending | pending |
| 021 | 889 | 82,394 | pending | pending |
| 029 | 289 | 41,691 | pending | pending |
| 033 | 142 | 18,675 | pending | pending |
| 034 | 462 | 477,524 | pending | pending |
| **Total source** | **5,266** | **1,578,541** | **46,116 completed/audited** | **291,857 completed/audited** |

The 291,857 crop annotation rows in 009/010 exceed the 126,806 source annotations emitted at least once because the official tiling pipeline can emit an object in multiple overlapping tiles. They are not unique physical panels. The two official minimum-size filters on station 010 reduce source annotation retention by two; station 009 retained every source annotation.

Complete twelve-station crop annotation totals, unique source-instance counts, class/object-size distributions, crop dimensions, empty-tile counts, total crop storage, and global retention rate are pending. Do not extrapolate from the partial station 012 output or count generated-but-unaudited tiles as certified statistics. The source-level exact-duplicate count is zero; seven reviewed candidates are related distinct captures.
