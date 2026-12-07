# Phase 11.4 dataset statistics

## Frozen source dataset

The verified source manifest contains **5,266 images** and **1,578,541 annotations** across the twelve development training stations. All images are 5,280×3,956 and the official 512×512, 448-stride geometry yields 108 possible windows per image, or 568,728 possible windows total. Manifest SHA-256 matches the frozen expected digest.

## Certified crops only

| Measure | Certified value |
|---|---:|
| Stations complete and independently audited | 2 / 12 |
| Crop tiles (009/010 only) | 46,116 |
| Crop annotation rows (009/010 only) | 291,857 |
| Empty crop tiles (009/010 only) | 15,167 |
| Unique source annotations retained | 126,804 / 126,806 (99.9984%) |
| Certified crop bytes (009/010) | 3,682,624,838 |
| Crop dimensions / classes | 512×512 / category id 1 |

Area bins for certified crop annotation rows using small `<=32²`, medium `<=96²`, large `>96²`: 33,482 / 125,715 / 132,660. These are annotation rows; overlap can replicate a source object across tiles.

Station 012 is partial and excluded from certified totals. At 12:02:39 IST its live inventory contained 56,852 image files totaling 5,162,134,212 bytes. Its COCO annotation file does not exist yet. Retained/filtered instance counts, empty crops, annotation area bins and whole-station audit statistics must be computed after `crop_coco.py` completes and the station audit passes. The other nine stations are queued. Do not publish final twelve-station statistics until their audits complete.
