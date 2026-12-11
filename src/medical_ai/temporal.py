"""Temporal label-change utilities for paired segmentation masks."""
from __future__ import annotations

import numpy as np

CHANGE_NEITHER = 0
CHANGE_PERSISTENT = 1
CHANGE_NEW = 2
CHANGE_RESOLVED = 3
CHANGE_TRANSITION = 4

CHANGE_NAMES = {
    CHANGE_NEITHER: "Neither",
    CHANGE_PERSISTENT: "Persistent same label",
    CHANGE_NEW: "New abnormality",
    CHANGE_RESOLVED: "Resolved abnormality",
    CHANGE_TRANSITION: "Label transition",
}


def temporal_change_map(segmentation1: np.ndarray, segmentation2: np.ndarray) -> np.ndarray:
    """Create codes 0–4 by comparing two supplied 3D integer label maps.

    0 = background at both timepoints
    1 = same non-background label at both timepoints
    2 = background -> non-background
    3 = non-background -> background
    4 = one non-background label -> a different non-background label
    """
    first = np.asarray(segmentation1)
    second = np.asarray(segmentation2)

    if first.ndim != 3 or second.ndim != 3:
        raise ValueError("Both segmentation inputs must be 3D arrays.")
    if first.shape != second.shape:
        raise ValueError(f"Segmentation shapes differ: {first.shape} != {second.shape}.")
    if not np.issubdtype(first.dtype, np.integer) or not np.issubdtype(second.dtype, np.integer):
        raise TypeError("Segmentation arrays must contain integer labels.")
    if np.any(first < 0) or np.any(second < 0):
        raise ValueError("Segmentation labels cannot be negative.")

    first_active = first != 0
    second_active = second != 0
    result = np.zeros(first.shape, dtype=np.uint8)

    persistent = first_active & second_active & (first == second)
    new = ~first_active & second_active
    resolved = first_active & ~second_active
    transition = first_active & second_active & (first != second)

    result[persistent] = CHANGE_PERSISTENT
    result[new] = CHANGE_NEW
    result[resolved] = CHANGE_RESOLVED
    result[transition] = CHANGE_TRANSITION
    return result


def temporal_change_counts(change_map: np.ndarray) -> dict[int, int]:
    """Count voxels for each defined temporal-change code (0–4)."""
    array = np.asarray(change_map)
    if array.ndim != 3:
        raise ValueError("change_map must be a 3D array.")
    if not np.issubdtype(array.dtype, np.integer):
        raise TypeError("change_map must contain integer codes.")
    unexpected = set(np.unique(array).tolist()) - set(CHANGE_NAMES)
    if unexpected:
        raise ValueError(f"Unexpected temporal-change codes: {sorted(unexpected)}")
    return {code: int(np.count_nonzero(array == code)) for code in CHANGE_NAMES}
