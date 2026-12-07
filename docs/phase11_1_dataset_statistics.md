# Phase 11.1 dataset statistics

Source training set: 5,266 images and 1,578,541 annotations across twelve official training stations. Per-station image/annotation counts: 009 58/16,697; 010 369/110,109; 012 979/450,500; 016 327/99,373; 017 508/80,835; 018 224/34,709; 019 492/69,384; 020 527/96,650; 021 889/82,394; 029 289/41,691; 033 142/18,675; 034 462/477,524.

Crop statistics below are complete only for independently audited stations 009 and 010. Together they have 46,116 crop images and 291,857 crop annotations. Station 010 has two intentional minimum-size filters; station 009 has none. Across those stations, the crop annotation count exceeds the source count because objects crossing crop windows can be represented in multiple tiles. This is not a unique-object count.

Station 012 remains partial, and stations 016, 017, 018, 019, 020, 021, 029, 033, and 034 have not yet been generated in the recovery run. Therefore whole-dataset crop counts, unique object totals, size distributions, empty crops, annotation retention, and final storage size are pending. Do not extrapolate them from partial outputs.
