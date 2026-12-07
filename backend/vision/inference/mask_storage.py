"""Atomic content-addressed storage for binary instance masks outside MongoDB."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from uuid import uuid4

import numpy as np


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def store_instance_mask(mask, *, root: str | Path, model_id: str, model_version: str,
                        source_image_id: str, geometry_version: str) -> dict:
    """Write one 2D binary mask as compressed NPZ and return Mongo-safe metadata.

    The returned relative content-addressed path is stable; MongoDB stores only
    dimensions, encoding, checksum and provenance, never the pixel array.
    """
    if not all(str(value).strip() for value in (model_id, model_version, source_image_id, geometry_version)):
        raise ValueError("Mask storage requires model, version, source-image and geometry provenance.")
    array = np.asarray(mask)
    if array.ndim != 2 or array.size == 0:
        raise ValueError("Instance mask must be a non-empty two-dimensional array.")
    if not np.isfinite(array).all() or not np.isin(array, [0, 1, False, True]).all():
        raise ValueError("Instance mask must contain only finite binary values 0 and 1.")
    binary = np.ascontiguousarray(array, dtype=np.uint8)
    root_path = Path(root).resolve()
    root_path.mkdir(parents=True, exist_ok=True)
    temporary = root_path / f".mask-{uuid4().hex}.tmp"
    try:
        with temporary.open("wb") as stream:
            np.savez_compressed(stream, mask=binary)
            stream.flush()
            os.fsync(stream.fileno())
        checksum = _sha256(temporary)
        relative = Path(checksum[:2]) / f"{checksum}.npz"
        destination = root_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if _sha256(destination) != checksum:
                raise IOError("Content-addressed mask path exists with a checksum mismatch.")
            temporary.unlink()
        else:
            os.replace(temporary, destination)
        return {
            "encoding": "npz-zlib-uint8-binary-v1", "path": relative.as_posix(),
            "width": int(binary.shape[1]), "height": int(binary.shape[0]),
            "sha256": checksum, "model_id": str(model_id),
            "model_version": str(model_version), "source_image_id": str(source_image_id),
            "geometry_version": str(geometry_version),
        }
    finally:
        if temporary.exists():
            temporary.unlink()


def load_instance_mask(reference: dict, *, root: str | Path) -> np.ndarray:
    if reference.get("encoding") != "npz-zlib-uint8-binary-v1":
        raise ValueError("Unsupported mask encoding.")
    relative = Path(str(reference.get("path", "")))
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Mask reference path must be relative and confined to the mask root.")
    root_path = Path(root).resolve()
    path = (root_path / relative).resolve()
    if root_path not in path.parents:
        raise ValueError("Mask reference escapes its configured root.")
    if not path.is_file() or _sha256(path) != reference.get("sha256"):
        raise ValueError("Mask file is missing or its checksum does not match.")
    with np.load(path, allow_pickle=False) as payload:
        if set(payload.files) != {"mask"}:
            raise ValueError("Mask archive has an unexpected payload.")
        array = payload["mask"]
    if array.dtype != np.uint8 or array.shape != (int(reference["height"]), int(reference["width"])):
        raise ValueError("Decoded mask dimensions or dtype do not match metadata.")
    if not np.isin(array, [0, 1]).all():
        raise ValueError("Decoded mask is not binary.")
    return array
