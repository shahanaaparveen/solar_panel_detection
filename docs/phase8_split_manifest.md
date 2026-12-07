# Phase 8 development split manifest

**Manifest version:** `pvis10k-v1-station-holdout-v1`  
**Status:** PROVISIONAL, station-disjoint; validation labels have been used previously in exploratory YOLO box-detector threshold work. This split is suitable for development bookkeeping but is not a never-before-seen independent holdout.

```yaml
dataset: PVIS-10K
dataset_version: 1.0.0
official_code_revision: dcc12f74240eedfca02ce928e36467e36540873a
seed: null  # no random image-level split; assignment is explicit by station
fit_stations: [009, 018]
validation_stations: [033]
sealed_official_test_stations: [004, 005, 006, 013, 022, 028, 030, 031, 032]
diagnostic_only_excluded_station: [024]
split_unit: source station
crop_leakage_rule: crops inherit their source station and may never cross partitions
validation_prior_use: station 033 previously used for YOLO box-detector threshold exploration
final_recipe: after preliminary station-disjoint schedule selection, train fresh on all 12 official train stations for 10 epochs
```

Acquisition and audit confirmed the publisher totals: 5,266 images and 1,578,541 instances across the twelve training stations. A future experiment may choose another station-disjoint fold if enough data and compute exist; it must receive a new versioned manifest before fitting. Do not tune on the nine sealed test stations. The official final ten-epoch recipe trains on all twelve train sites from the original pretrained initialization; it does not resume a preliminary validation checkpoint.
