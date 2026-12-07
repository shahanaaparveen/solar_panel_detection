# Phase 11.2 dataset release manifest

**No certified twelve-station dataset release has been created.** Release gates require all twelve station crops to exist, all twelve independent audits to pass, complete crop/source lineage, split assignment verification, finalized statistics and input/output checksums. At this snapshot only 009 and 010 are audited complete; 012 is active and the other nine stations are queued.

Do not create a release folder that could be mistaken for the certified release. All large artifacts remain outside Git. The following inputs are frozen or already verified and should be included by reference in the eventual release:

| Artifact | Current location | State |
|---|---|---|
| Original training split manifest | `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl` | SHA-256 verified; preserve unchanged |
| Hash-enriched training manifest | `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.jsonl` | 5,266 records; source SHA-256/pHash included |
| Fresh source image audit | `D:\SolarInspectTraining\reports\phase11_1_exact_manifest_image_audit.json` | 5,266 images, zero issues, zero exact duplicates |
| Near-duplicate review | `D:\SolarInspectTraining\reports\phase11_1_near_duplicate_candidates_fresh.json` | Seven candidates visually classified |
| 009/010 recovery copy manifest | `D:\SolarInspectTraining\manifests\phase11_1_recovery_file_manifest.jsonl` | 46,120 files, zero hash mismatches |
| Twelve-station crop lineage | Not yet emitted | Blocked on remaining station outputs and audits |

Release identifier is intentionally not assigned until all station outputs and audits pass. The eventual release should include source image/COCO hashes, crop image/COCO hashes, lineage JSONL and checksum, station audit reports and checksums, split manifest/hash, duplicate review, statistics, official preprocessing revision/configuration, and a reproducibility report. It must contain no held-out test-station material and must not overwrite prior releases.
