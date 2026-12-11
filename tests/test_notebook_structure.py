import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = [
    ROOT / "notebooks" / "00_2D_to_3D_Reconstruction.ipynb",
    ROOT / "notebooks" / "01_UCSF_Temporal_Analysis.ipynb",
    ROOT / "notebooks" / "02_UCSF_Advanced_Temporal_Morphometry.ipynb",
    ROOT / "notebooks" / "03_UCSF_3D_Temporal_Visualization.ipynb",
    ROOT / "notebooks" / "04_UCSF_Automated_Patient_Report.ipynb",
    ROOT / "application" / "experimental" / "Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb",
]


@pytest.mark.parametrize("notebook_path", NOTEBOOKS, ids=lambda path: path.name)
def test_notebook_is_valid_json_and_has_no_saved_outputs(notebook_path):
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    assert isinstance(notebook["cells"], list)
    assert notebook["cells"]
    assert all(not cell.get("outputs") for cell in notebook["cells"] if cell["cell_type"] == "code")
