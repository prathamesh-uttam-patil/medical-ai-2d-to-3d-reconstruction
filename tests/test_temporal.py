import numpy as np
import pytest

from medical_ai.temporal import temporal_change_counts, temporal_change_map


def test_temporal_change_map_codes():
    first = np.array([0, 1, 2, 3, 4, 1, 0], dtype=np.uint8).reshape(1, 1, 7)
    second = np.array([0, 1, 0, 3, 2, 2, 2], dtype=np.uint8).reshape(1, 1, 7)

    result = temporal_change_map(first, second)
    assert result.dtype == np.uint8
    assert result.ravel().tolist() == [0, 1, 3, 1, 4, 4, 2]
    assert temporal_change_counts(result) == {0: 1, 1: 2, 2: 1, 3: 1, 4: 2}


def test_temporal_map_rejects_shape_mismatch():
    with pytest.raises(ValueError, match="shapes differ"):
        temporal_change_map(np.zeros((2, 2, 2), dtype=np.uint8), np.zeros((2, 2, 3), dtype=np.uint8))


def test_temporal_map_rejects_non_integer_labels():
    with pytest.raises(TypeError, match="integer labels"):
        temporal_change_map(np.zeros((2, 2, 2), dtype=float), np.zeros((2, 2, 2), dtype=np.uint8))


def test_temporal_map_rejects_negative_labels():
    first = np.zeros((2, 2, 2), dtype=np.int16)
    first[0, 0, 0] = -1
    with pytest.raises(ValueError, match="negative"):
        temporal_change_map(first, np.zeros_like(first))
