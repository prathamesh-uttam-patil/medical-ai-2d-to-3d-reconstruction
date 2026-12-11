import numpy as np
import pytest

from medical_ai.geometry import world_centroid


def test_world_centroid_applies_affine():
    mask = np.zeros((3, 3, 3), dtype=np.uint8)
    mask[0, 0, 0] = 1
    mask[2, 2, 2] = 1
    affine = np.array([
        [2.0, 0.0, 0.0, 10.0],
        [0.0, 3.0, 0.0, 20.0],
        [0.0, 0.0, 4.0, 30.0],
        [0.0, 0.0, 0.0, 1.0],
    ])

    assert np.allclose(world_centroid(mask, affine), [12.0, 23.0, 34.0])


def test_world_centroid_returns_none_for_empty_mask():
    assert world_centroid(np.zeros((2, 2, 2), dtype=np.uint8), np.eye(4)) is None


def test_world_centroid_rejects_invalid_affine():
    with pytest.raises(ValueError, match="4x4"):
        world_centroid(np.ones((2, 2, 2), dtype=np.uint8), np.eye(3))
