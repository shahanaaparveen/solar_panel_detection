# Panel instance-segmentation training report

**Status: NOT TRAINED.** No Solar Inspect instance-segmentation checkpoint was produced in Phase 7.

The official first baseline selected for a future run is the PVDataset Mask R-CNN R50-FPN configuration at the locally pinned official source revision. It has a one-class `pv_panel` mask head, configured pretrained ResNet-50 initialization, official ten-epoch schedule and upstream two-A800 training record. This is a planned baseline, not an experiment result.

The present dataset has only three of twelve training station archives (009, 018, 033), and the host has CPU-only PyTorch. The existing prepared pilot was converted to YOLO bounding-box labels; it does not retain source instance masks and cannot produce a valid Mask R-CNN training set. The official source crop data is absent. No segmentation loss, epoch, checkpoint, checkpoint hash, validation metric or visual prediction is reported.

When the data and hardware gates are met, record the exact source revision, config hash, pretrained-weight provenance/license/hash, station manifest, crop manifest, seed, optimizer, resolution, batch size, epochs, runtime, logs and checkpoint hash in an external immutable run directory. Use validation stations within the official train split for candidate selection. Keep the official final nine sealed until configuration freeze.
