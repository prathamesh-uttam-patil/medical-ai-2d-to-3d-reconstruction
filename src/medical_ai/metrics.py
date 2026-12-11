"""Mask overlap and physical-volume measurements.

These functions operate on supplied masks. They do not predict or infer labels.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


def _as_mask(mask: np.ndarray, *, name: str) -> np.ndarray:
    array = np.asarray(mask)
    if array.ndim != 3:
        raise ValueError(f"{name} must be a 3D array; got shape {array.shape}.")
    return array.astype(bool, copy=False)


def _validate_same_shape(mask1: np.ndarray, mask2: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    first = _as_mask(mask1, name="mask1")
    second = _as_mask(mask2, name="mask2")
    if first.shape != second.shape:
        raise ValueError(f"Masks must have identical shapes; got {first.shape} and {second.shape}.")
    return first, second


def dice_coefficient(mask1: np.ndarray, mask2: np.ndarray) -> float:
    """Return Dice overlap; NaN when both masks are empty."""
    first, second = _validate_same_shape(mask1, mask2)
    size1 = int(np.count_nonzero(first))
    size2 = int(np.count_nonzero(second))
    denominator = size1 + size2
    if denominator == 0:
        return math.nan
    intersection = int(np.count_nonzero(first & second))
    return float(2.0 * intersection / denominator)


def jaccard_index(mask1: np.ndarray, mask2: np.ndarray) -> float:
    """Return Jaccard overlap; NaN when both masks are empty."""
    first, second = _validate_same_shape(mask1, mask2)
    union = int(np.count_nonzero(first | second))
    if union == 0:
        return math.nan
    intersection = int(np.count_nonzero(first & second))
    return float(intersection / union)


def label_volume_cm3(mask: np.ndarray, voxel_spacing_mm: Sequence[float]) -> float:
    """Calculate the volume of a 3D mask in cm³ from (x, y, z) spacing in mm."""
    array = _as_mask(mask, name="mask")
    spacing = np.asarray(tuple(voxel_spacing_mm), dtype=np.float64)
    if spacing.shape != (3,):
        raise ValueError("voxel_spacing_mm must contain exactly three values (x, y, z).")
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Voxel spacing values must be finite and greater than zero.")
    voxel_volume_cm3 = float(np.prod(spacing) / 1000.0)
    return float(np.count_nonzero(array) * voxel_volume_cm3)
