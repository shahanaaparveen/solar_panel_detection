# Instance mask storage design

Full-resolution binary masks are **not** embedded as arrays in MongoDB. `backend/vision/inference/mask_storage.py` writes a 2D binary mask to a compressed NPZ file under an explicit external root, addressed by the file's SHA-256 (`<root>/<hash-prefix>/<sha256>.npz`). Writes use a temporary file followed by atomic replacement. Repeating an identical write returns the same content-addressed object. Loading rejects path traversal, missing/corrupt checksums, wrong dimensions, wrong dtype and non-binary content.

The Mongo-safe `mask_reference` contains encoding, relative path, width/height, SHA-256, model ID/version, source image ID and geometry version. It can be embedded in `geometry_v2`; the full polygon components remain available to reports and reconstruct the vector geometry without decoding the raster. The helper requires an explicit storage root so production code cannot silently write to ephemeral local storage.

Focused tests exercise round-trip encoding, metadata and tamper detection. This is filesystem-backed local storage, not an object-store integration. Production deployment must configure durable shared storage, backups, access controls and retention; no Mongo/GridFS or cloud storage was introduced. The choice avoids the MongoDB BSON document-size limit and keeps large mask payloads out of project records.
