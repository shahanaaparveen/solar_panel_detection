# Panel model inference report

**Status: BLOCKED — no genuine instance-segmentation weights are available.**

The local `best.pt` was opened with Ultralytics and reports task `detect`, model `DetectionModel`, and class `{0: pv_panel}`. It is a real box-pilot checkpoint, not an instance-segmentation checkpoint. Its SHA-256 is `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97`.

Phase 6 provides the versioned instance prediction contract, full-mask conversion path and mask reference storage design. No checkpoint was loaded through that path, and no genuine masks, polygons, inference timings or model manifest were generated in Phase 7. The production panel role remains `MODEL_UNAVAILABLE`; the RGB-defect and thermal roles remain separately unavailable. No synthetic predictions were inserted to simulate an inference run.
