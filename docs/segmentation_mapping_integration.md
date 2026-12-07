# Segmentation mapping integration

The panel postprocessor accepts canonical `geometry_v2` or the existing one-ring `mask`/`polygon` values. `panel_record` keeps the legacy `geometry` ring and attaches the validated full object with confidence and lineage fields. Row/column span calculations read all exterior components when available, while single-ring consumers continue to work. MongoDB mapping documents already persist the mapper's panel objects; the new geometry remains ordinary JSON metadata. Mask pixels are stored externally through the explicit mask-storage helper and only their checksummed references belong in a geometry record.

`map_segmentation_predictions` is the role-specific adapter. It refuses mixed image/job/inspection inputs and tile-local geometry, calls existing gap-aware row/column and region mapping, and returns job-scoped panel identities. Synthetic contract tests cover legacy and multi-component inputs, lineage, and cross-job rejection.

This proves the software adapter accepts synthetic valid geometries. It does not prove that a real segmentation checkpoint produces usable geometry, that full Solar Inspect image-processing jobs persist masks, or that mapped panels align with ground truth. The production registry remains `MODEL_UNAVAILABLE` for all three roles.
