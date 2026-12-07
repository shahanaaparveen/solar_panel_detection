# Phase 11.3 dataset statistics

## Source totals

The training-only source manifest has 5,266 images and 1,578,541 annotations. All source images in the frozen v3 manifest are 5,280×3,956. Each yields 108 nominal 512×512 tiles at stride 448: 568,728 expected source windows across all twelve stations.

| Station | Source images | Source annotations | Crop tiles certified | Crop annotation rows certified | Empty tiles | Unique source annotations retained |
|---|---:|---:|---:|---:|---:|---:|
| 009 | 58 | 16,697 | 6,264 | 39,891 | 2,139 | 16,697 |
| 010 | 369 | 110,109 | 39,852 | 251,966 | 13,028 | 110,107 |
| 012 | 979 | 450,500 | 0 certified (40,728 being generated at snapshot) | pending | pending | pending |
| 016 | 327 | 99,373 | pending | pending | pending | pending |
| 017 | 508 | 80,835 | pending | pending | pending | pending |
| 018 | 224 | 34,709 | pending | pending | pending | pending |
| 019 | 492 | 69,384 | pending | pending | pending | pending |
| 020 | 527 | 96,650 | pending | pending | pending | pending |
| 021 | 889 | 82,394 | pending | pending | pending | pending |
| 029 | 289 | 41,691 | pending | pending | pending | pending |
| 033 | 142 | 18,675 | pending | pending | pending | pending |
| 034 | 462 | 477,524 | pending | pending | pending | pending |
| **Total source** | **5,266** | **1,578,541** | **46,116 certified** | **291,857 certified** | **15,167 certified** | **126,804 / 126,806 for 009/010** |

The two finished stations have one class (`category_id=1`). Their crop annotation area bins using `small <= 32²`, `medium <= 96²`, `large > 96²` are 33,482 / 125,715 / 132,660 respectively. All certified tiles are 512×512. Combined unique-source retention is 126,804 / 126,806 (99.9984%) for 009/010; exactly two unique station-010 source annotations have no retained crop and both are verified official minimum-size filters. Other cropper filter counts are window events, not counts of unique lost source objects: 009 reports 768 below-minimum and 118 zero-pixel-mask events; 010 reports 5,782 below-minimum and 884 zero-pixel-mask events. They can repeat across intersecting windows. Empty tiles are 2,139 and 13,028.

Completed 009/010 output occupies 3,682,624,838 bytes total (588,802,608 and 2,943,822,454 JPEG bytes; remaining bytes are station COCO/report files). Station 012 currently has 3,709,882,696 bytes of partial output at the live snapshot, excluded from certified totals. Whole-dataset crop annotation count, retained/filtered totals, object-size bins, empty crops, duplicate records, output storage and retention rate remain pending. Crop annotation rows include overlap replication and must not be described as unique panels.
