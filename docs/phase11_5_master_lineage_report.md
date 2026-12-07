# Phase 11.5 master lineage report

**Status: BLOCKED until all twelve station audits pass.** The master crop-lineage manifest and lineage validation have not been generated. Station 012 is active; nine stations are queued. The available per-station builder must not be run against mutable or uncertified data.

The frozen source split v1 manifest was rehashed in this phase and still matches `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`. The hash-enriched v3 manifest is preserved separately. Source fit/validation are station-disjoint (009/018 fit; 033 validation; 4,842 development images excluded); prior station 033 threshold-exploration use remains a disclosure. The seven reviewed near-duplicate candidates remain documented, with no cross-split candidate pair. No held-out test station was read.

After all station audits pass, generate the complete manifest outside Git, preferably JSONL or SQLite at this scale. Include source station/image ID and SHA-256, original annotation ID/polygon, crop ID/path/SHA-256, tile origin, dimensions, transformed polygon/bbox, class, retention/filter reason, and preprocessing version. Validate all IDs and paths, polygon and bbox geometry, split inheritance, filtering reconciliation, and hashes. A crop annotation row is not a unique physical panel ID; do not infer panel identity.

No twelve-station lineage checksum or crop-level leakage claim is available yet. A final release hash must be recorded only after the complete manifest and all validation reports are stable.
