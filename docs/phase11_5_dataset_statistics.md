# Phase 11.5 dataset statistics

## Source set

The frozen development manifest contains 5,266 images and 1,578,541 source annotations across the twelve training stations. The pinned crop geometry produces 108 possible 512×512 windows per 5,280×3,956 image, or 568,728 theoretical windows. The v1 manifest SHA-256 matches the frozen expected digest.

## Certified data only

| Measure | Certified 009/010 value |
|---|---:|
| Stations audited | 2 / 12 |
| Crop tiles | 46,116 |
| Crop annotation rows | 291,857 |
| Empty tiles | 15,167 |
| Retained unique source annotations | 126,804 / 126,806 (99.9984%) |
| Crop output size | 3,682,624,838 bytes |
| Class / dimensions | category id 1 / 512×512 |
| Small / medium / large rows (`<=32²`, `<=96²`, `>96²`) | 33,482 / 125,715 / 132,660 |

These are two-station results, not complete-dataset figures. Crop annotations include overlap replication; they must not be summed or presented as unique panels. Only two source IDs are not retained in the certified set and both are documented official minimum-size filters.

Station 012 is excluded from certified totals. At the 2026-12-04 12:20:07 IST observation it had 63,330 image files (5,709,115,966 bytes), no completed COCO annotations, and a live worker. The remaining nine stations have no completed crops. Whole-dataset retained/filtered counts, empty tiles, class/area distributions, annotation retention, output storage and failure totals remain uncomputed until every station finishes and passes independent audit.
