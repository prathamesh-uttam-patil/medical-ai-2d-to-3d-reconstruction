"""Coordinate utilities for 3D segmentation masks."""
from __future__ import annotations

import numpy as np


def world_centroid(mask: np.ndarray, affine: np.ndarray) -> np.ndarray | None:
    """Return the mask centroid in world coordinates, or None for an empty mask.

    The affine must map the mask's array index order (i, j, k) into world coordinates.
    """
    array = np.asarray(mask)
    transform = np.asarray(affine, dtype=np.float64)
    if array.ndim != 3:
        raise ValueError(f"mask must be 3D; got shape {array.shape}.")
    if transform.shape != (4, 4):
        raise ValueError("affine must be a 4x4 matrix.")
    if not np.all(np.isfinite(transform)):
        raise ValueError("affine must contain only finite values.")

    coordinates = np.argwhere(array != 0)
    if coordinates.size == 0:
        return None
    centroid_voxel = coordinates.mean(axis=0)
    homogeneous = np.append(centroid_voxel, 1.0)
    return (transform @ homogeneous)[:3]
