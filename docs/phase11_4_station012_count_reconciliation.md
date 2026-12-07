# Phase 11.4 station 012 count reconciliation

**Result: RECONCILED — asynchronous log and filesystem snapshots.** The reported log counter 40,597 and directory count 40,728 differ by 131. The exact original capture timestamps were not retained, so the two values cannot be represented as one atomic snapshot.

The recovery log subsequently contains exactly the 131 accepted tile records from counters 40,598 through 40,728. All 131 names are unique, present under station 012, nonempty, and independently decoded as valid 512×512 JPEGs. SHA-256 was calculated for each; all 131 hashes are distinct. Their write times span `2026-12-04T05:50:06.9145893Z` through `2026-12-04T05:50:32.7976314Z`. No temporary, stale, duplicate-name, missing or unrecognized file was found in this 131-file set.

| Classification of the 131 reported difference | Count | Evidence |
|---|---:|---|
| Tile records after reported progress counter | 131 | Log counters 40,598–40,728, inclusive |
| Valid completed JPEG outputs | 131 | Present, nonzero, PIL verify/decode, 512×512 |
| Duplicate names / duplicate SHA-256 content | 0 / 0 | 131 unique paths and hashes |
| Temporary / stale / unrecognized / missing | 0 / 0 / 0 / 0 | All 131 paths match the cropper's tile naming pattern and exist |

This reconciles the reported count gap as progress capture skew. It does not certify the whole active station; station 012 is still being written and must receive its independent audit only after a successful `STATION_DONE=012` transition.

Machine-readable evidence, including all 131 filenames, sizes, modification times and SHA-256 values, is at `D:\SolarInspectTraining\reports\phase11_4_station012_count_reconciliation.json` (outside Git). The initial 131-value snapshot time was not preserved; the later synchronized sampling window and follow-up log confirmation are recorded in that JSON.
