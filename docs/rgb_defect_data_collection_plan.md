# RGB defect data collection plan

PVIS-10K is panel-instance geometry data, not a verified defect-label dataset. Do not turn its panel polygons into defect labels or treat RGB appearance as defect evidence.

Collect RGB images with documented camera, distance, angle, illumination, site, date and panel/module identity. Include expert-confirmed defect instances and explicit normal examples. Label defect type, polygon or box boundary, severity, visibility/occlusion, confidence and reviewer. Preserve an `unknown`/`needs review` option. Define classes from an electrical/inspection taxonomy before labeling; keep defect classes distinct from panel presence.

Split by site and acquisition session before augmentation. Keep images of the same physical module, burst, flight and near-duplicate capture in one partition. Maintain separate train, validation and locked independent test sets, with class/site coverage reported. Include hard negatives such as roof fixtures, rails, shadows and reflections only when observed and agreed by reviewers. Run duplicate and leakage checks using file hashes and perceptual similarity.

Require two-pass annotation with adjudication, a written polygon/box convention, inter-annotator agreement, class definitions, minimum image quality and a change log. Store original immutable imagery and annotations separately from derived crops. Before model training, produce a class-wise count, site-wise split audit, annotation QA report and approved data license record. Until such data exists, the RGB defect role must remain unavailable.
