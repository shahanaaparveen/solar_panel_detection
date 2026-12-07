# Phase 11.1 exact duplicate report

The permitted scope is the exact 5,266 training-image manifest; no held-out test images were read. The fresh Phase 11.1 scan decoded and hashed 5,266 images, found zero image issues and zero exact SHA-256 duplicate groups. The hash-enriched v3 manifest records one SHA-256 per source image and preserves station and filename provenance.

Machine report: `D:\SolarInspectTraining\reports\phase11_1_exact_manifest_image_audit.json`; SHA-256 `e9c9f390ce10bb6e2a2b6d8636e2748b1cba39b2a1f54827a65977c12bc81fe8`. Result: 5,266 unique image records, 5,266 unique SHA-256 values, zero duplicate groups, zero issues.

Reproducible commands:

```powershell
backend\.venv\Scripts\python.exe backend\training\audit_pvis10k_images.py `
  --data-root D:\SolarInspectData\phase7_2026-12-01\official_train `
  --stations 009 010 012 016 017 018 019 020 021 029 033 034 `
  --near-distance 4 `
  --output D:\SolarInspectTraining\reports\phase11_1_exact_manifest_image_audit.json
```

Source images are never deleted or auto-excluded. Candidate-level exact and near-duplicate evidence is retained outside Git.
