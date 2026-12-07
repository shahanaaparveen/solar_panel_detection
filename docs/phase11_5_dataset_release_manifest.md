# Phase 11.5 dataset release manifest

**Release state: NOT CREATED.** A releasable dataset requires twelve completed crop trees, passing independent station audits, complete crop/source lineage, leakage checks, final statistics and visual review. Only 009/010 currently meet the prior certification gates; 012 is still running.

Do not create a placeholder release or overwrite a prior version. Once all gates pass, write a new versioned release under external storage, not Git. The release should carry:

- Release ID and timestamp, source archive/version and source-station manifest.
- Frozen v1/v3 split manifest checksums and the duplicate/near-duplicate report.
- Per-station COCO annotation and crop file manifests with file counts and SHA-256.
- Master lineage manifest and validation report hashes.
- Preprocessing revision, crop size/stride/filter policy, class mapping and exact reproduction commands.
- Final per-station and aggregate statistics, audit summaries and viewed visual evidence.
- Explicit exclusion of all nine held-out test stations and any known split caveats.

The v1 source manifest remains unchanged and its SHA-256 is still `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`. No final dataset release hash exists because the release artifacts do not exist yet.

Existing 009/010 recovery evidence is preserved and must be carried forward, not regenerated: external file-level manifest SHA-256 `267ab74c03cc5263e726e93b8ca2170f1d5887edc42aab13f89518fe69862f46`, summary SHA-256 `fe1a5cc4aa42bfb7b6fe5e6965af6924a66d872d5875c496b448cc88a682caae`, 46,120 checked files and zero mismatches.
