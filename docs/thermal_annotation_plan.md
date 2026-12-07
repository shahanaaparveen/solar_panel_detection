# Thermal annotation plan

Thermal defects require radiometric context and panel-level localization. False-color PNGs without temperatures, camera calibration or trustworthy localization labels cannot validate a thermal defect detector. Existing public Mendeley UAV hotspot v3 files were decoded, but the main archive contains no usable box/mask labels, class map or `data.yaml`; it is not training-ready. Preserve the audit and do not infer defects from image color alone.

For new data, retain original radiometric measurements (preferably calibrated temperature matrices), sensor model, emissivity/reflected-temperature settings, distance, weather, flight geometry and RGB/thermal registration metadata. Record whether the image is radiometric, palette-rendered or normalized; never mix these without explicit preprocessing metadata.

Annotate each physical panel footprint and defect region separately. Record defect class, temperature delta and reference region when supported, severity, confidence, occlusion, label source and reviewer. Include normal panels, known confounders and ambiguous cases. Have qualified reviewers adjudicate suspected hotspots against maintenance or electrical inspection evidence where possible.

Split by site, flight, physical panel and capture session. Prevent adjacent frames and repeated views from crossing splits. Lock a site-disjoint independent test and document label completeness. Validate registration error and image-to-panel correspondence before model training. Until complete, traceable, licensed annotations and independent evaluation exist, the thermal-defect model role remains `MODEL_UNAVAILABLE`.
