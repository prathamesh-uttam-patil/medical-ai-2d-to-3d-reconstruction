import math

import numpy as np
import pytest

from medical_ai.metrics import dice_coefficient, jaccard_index, label_volume_cm3


def test_overlap_scores_for_known_masks():
    first = np.zeros((2, 2, 2), dtype=np.uint8)
    second = np.zeros_like(first)
    first[0, 0, 0] = first[0, 0, 1] = first[0, 1, 0] = 1
    second[0, 0, 0] = second[0, 0, 1] = second[1, 1, 1] = 1

    assert dice_coefficient(first, second) == pytest.approx(2 / 3)
    assert jaccard_index(first, second) == pytest.approx(0.5)


def test_empty_masks_return_nan_overlap():
    empty = np.zeros((2, 2, 2), dtype=np.uint8)
    assert math.isnan(dice_coefficient(empty, empty))
    assert math.isnan(jaccard_index(empty, empty))


def test_overlap_rejects_shape_mismatch():
    with pytest.raises(ValueError, match="identical shapes"):
        dice_coefficient(np.zeros((2, 2, 2)), np.zeros((2, 2, 3)))


def test_label_volume_uses_mm_to_cm_conversion():
    mask = np.zeros((2, 2, 2), dtype=np.uint8)
    mask.flat[:2] = 1
    assert label_volume_cm3(mask, (1.0, 2.0, 5.0)) == pytest.approx(0.02)


@pytest.mark.parametrize("spacing", [(1.0, 2.0), (1.0, 0.0, 2.0), (1.0, float("nan"), 2.0)])
def test_label_volume_rejects_invalid_spacing(spacing):
    with pytest.raises(ValueError):
        label_volume_cm3(np.ones((2, 2, 2), dtype=np.uint8), spacing)
