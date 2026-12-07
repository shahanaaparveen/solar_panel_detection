# Phase 8.3 stratified crop visual audit

**Status: NOT COMPLETE.** One pilot overlay exists outside Git, and station 009 has passed a numeric geometry/file audit. These are not a twelve-station visual audit. Station 010's audit is still running, and the crop job is at station 012. No claim is made that representative examples from all stations have been visually inspected.

## Required sample and evidence

Once crop generation and the independent audit for a station finish, select samples with a fixed recorded random seed and include station/source/crop IDs, source and crop hashes, crop window, source/crop annotation IDs and selection stratum. The stratification must cover, where present:

- dense and sparse arrays; single and multi-instance tiles;
- small and large panel instances;
- objects clipped at tile edges and source objects represented in overlapping tiles;
- multipart polygons and empty/near-empty tiles;
- low-contrast images and difficult perspective/foreshortening cases.

For each selected tile, create a contact sheet showing the source image with source polygons, the generated crop with transformed polygons and boxes, a rasterized-mask overlay, and crop polygons reconstructed in source coordinates. Preserve the original source/crop COCO references and hashes. Record unavailable strata rather than silently substituting easy examples.

## Review record

Visual review must inspect the rendered examples for shifts, scale errors, missing/clipped components, merged neighbours, split/duplicate instances, incorrect boxes and boundary artifacts. A generated contact sheet alone is not a PASS. Record reviewer, sample-manifest hash, inspected image paths and per-station findings in the external report, then summarize outcomes here.

Output location planned outside Git: `D:\SolarInspectTraining\visual_audit\phase8_stratified_v1\`. Sample manifest and image sheets are not yet generated because only stations 009 and 010 have completed crop generation, and 010's audit is pending. The existing pilot overlay at `D:\SolarInspectTraining\reports\phase8_gt_crop_overlay_pilot_009.png` covers only one source image. I inspected that contact sheet during this continuation: the shown empty and multi-instance tiles are rendered, and visible polygon outlines broadly follow the panel regions. This is a limited pilot spot-check only; it does not substitute for the seeded all-station sample, boundary/clipping review or independent visual acceptance.
