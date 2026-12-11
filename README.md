# Medical AI — 2D-to-3D MRI Reconstruction & Longitudinal Analysis

Research/education prototype exploring volumetric MRI reconstruction, 3D visualization, descriptive segmentation analysis, and longitudinal comparison of supplied MRI segmentation masks. The current implementation is a computational image-processing workflow, not a trained machine-learning tumor detector or segmentation model.

> **Research-use only. Not a medical device.** This repository does not diagnose disease, recommend treatment, or independently detect/segment tumors. Segmentation metrics are computed from masks supplied by the user; they are not predictions from a trained model.

## Project at a glance

The project brings together Google Colab notebooks and a Gradio interface for:
- Loading and validating MRI volumes and their spatial metadata.
- Reconstructing 3D representations from volumetric MRI data and ordered 2D image slices.
- Viewing orthogonal image planes and 3D visualizations.
- Comparing compatible longitudinal segmentation masks.
- Calculating descriptive label volumes, overlap scores, centroid and morphology measurements where inputs permit.
- Visualizing temporal label changes and exporting reports.

## Current application

The latest flexible Gradio application notebook is:

`application/medical_ai_app.py` (Python runner)\n\n`application/experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb` (Colab notebook)

It is intentionally marked **experimental**. The app remains **experimental**. Its notebook version received a syntax check and an RGB PNG preview-export smoke test, but the consolidated app still needs end-to-end testing for all supported input profiles. The Python runner is an extracted mirror of the notebook's executable cell; CI checks its syntax, not full runtime behavior.

## Input profiles represented in the application

1. **Longitudinal UCSF ZIP with segmentation masks** — enables mask-derived metrics when the expected timepoint files and compatible geometry are present.
2. **FLAIR-only longitudinal UCSF ZIP** — supports image-level FLAIR comparison only; without segmentation masks, segmentation-derived metrics and label-change maps are unavailable.
3. **Single 3D NIfTI volume** — supports orthogonal views and intensity-based visualization.
4. **2D image slice stack** — supports ordered PNG/JPG/JPEG/TIFF/BMP image series. Supply correct pixel and slice spacing for physical measurements; otherwise dimensions remain in voxel-index units.

## Longitudinal label mapping

| Label | Region |
|---:|---|
| 0 | Background |
| 1 | Tumor necrosis |
| 2 | Edema |
| 3 | Enhancing tumor |
| 4 | Resection cavity |

The application compares the supplied UCSF segmentation masks. It does not generate these labels.

## Repository layout

```text
.
├── application/
│   └── experimental/
│       └── Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb
├── architecture/
│   └── README.md
├── documentation/
│   ├── Installation_Guide.md
│   ├── User_Manual.md
│   └── Technical_Documentation.md
├── notebooks/
│   ├── 00_2D_to_3D_Reconstruction.ipynb
│   ├── 01_UCSF_Temporal_Analysis.ipynb
│   ├── 02_UCSF_Advanced_Temporal_Morphometry.ipynb
│   ├── 03_UCSF_3D_Temporal_Visualization.ipynb
│   └── 04_UCSF_Automated_Patient_Report.ipynb
├── results/
│   └── README.md
├── tests/
│   └── README.md
├── REFERENCES.md
├── requirements.txt
└── .gitignore
```

## Quick start

1. Open the relevant notebook from this repository in Google Colab.
2. Read the notebook's input requirements and limitations before uploading data.
3. Run cells in order. The one-cell analysis/application notebooks install their required packages when executed.
4. Upload only data that you are authorized to process.
5. Review geometry and validation messages before interpreting measurements.

For a detailed application walkthrough, see [documentation/User_Manual.md](documentation/User_Manual.md). For environment setup, see [documentation/Installation_Guide.md](documentation/Installation_Guide.md).

## The source entry point\n\nRun the executable app script with `python application/medical_ai_app.py`. The reusable core utilities are under `src/medical_ai/`; the app script is an extracted runner and still contains its own self-contained processing functions.\n\n## Python source package and tests

Reusable, unit-tested core utilities are available under `src/medical_ai/`:

- `metrics.py`: Dice, Jaccard and mask-volume calculations.
- `temporal.py`: temporal change-map codes and voxel counts.
- `geometry.py`: mask centroid transformed through a 4×4 affine.
- `io.py`: safe ZIP extraction with path-traversal and symlink checks.

These source utilities form a reusable core layer. The Colab notebooks remain self-contained at this stage; the full Gradio app and notebook pipeline have not yet been refactored to import every helper from this package.

Run the automated suite in Python 3.12+:

```bash
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps -e .
python -m pytest -q
```

GitHub Actions runs the same suite on pushes and pull requests. These tests cover the core utilities and notebook file structure; they do **not** replace end-to-end acceptance testing of all four Gradio input profiles.

## Open notebooks in Google Colab

| Workflow | Notebook |
|---|---|
| General 2D-to-3D / DICOM reconstruction | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/notebooks/00_2D_to_3D_Reconstruction.ipynb) |
| UCSF temporal analysis | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/notebooks/01_UCSF_Temporal_Analysis.ipynb) |
| Advanced temporal morphometry | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/notebooks/02_UCSF_Advanced_Temporal_Morphometry.ipynb) |
| 3D temporal visualization | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/notebooks/03_UCSF_3D_Temporal_Visualization.ipynb) |
| Automated analysis report | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/notebooks/04_UCSF_Automated_Patient_Report.ipynb) |
| Flexible Gradio app (experimental) | [Open in Colab](https://colab.research.google.com/github/prathamesh-uttam-patil/medical-ai-2d-to-3d-reconstruction/blob/main/application/experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb) |

## Data and provenance

The development workflow has used:
- Medical Segmentation Decathlon (MSD), Task01 BrainTumour, for multi-modal MRI workflow development.
- UCSF Adult Longitudinal Post-Treatment Diffuse Glioma MRI for longitudinal analysis workflow development.

Do **not** commit raw medical datasets, patient-specific scan archives, segmentation masks, or identifiable reports. Obtain data from the official dataset providers and follow their terms, permissions, and citation requirements. This repository intentionally excludes all such data.

## Interpretation and validation limits

- Volumes and label-wise changes are derived from supplied masks, not independently predicted tumor segmentations.
- Dice and Jaccard compare the two supplied masks. They are not model accuracy measures without independent ground truth.
- Matching array shape or affine metadata alone does not establish anatomical registration. Centroid displacement and surface distances require registration to a common physical space.
- The approximate MRI foreground envelope is not a validated brain-extraction model.
- Plain image stacks do not contain tumor labels. A reconstructed 3D intensity volume is not tumor segmentation.
- No result should be interpreted as diagnosis, prognosis, treatment response, or clinical advice.

## Verification status

- One inspected UCSF longitudinal case: earlier execution of temporal analysis, morphometry, 3D temporal visualization, and report generation was completed.
- A second inspected UCSF archive contained only two FLAIR timepoints and a FLAIR subtraction volume, without segmentation masks or the other MRI modalities. That archive supports FLAIR-level image comparison only.
- Latest flexible application: syntax and preview-export smoke tests completed; end-to-end acceptance testing for all four input profiles remains outstanding.

See [documentation/Technical_Documentation.md](documentation/Technical_Documentation.md) for processing details and known limitations. See [architecture/README.md](architecture/README.md) for the system and processing diagrams, [tests/README.md](tests/README.md) for automated and manual validation details, [results/synthetic_example/](results/synthetic_example/) for illustrative synthetic outputs, and [REFERENCES.md](REFERENCES.md) for dataset citations and access terms.

## Dependencies

Install with:

```bash
pip install -r requirements.txt
```

The direct application and notebook dependencies are pinned in `requirements.txt` for Python 3.12+. Transitive dependencies are still resolved by pip, so this is not a hash-locked environment. The self-contained notebooks also use these direct pins when they need to install missing packages.

## Privacy and security

- Never commit patient data, identifiable metadata, raw dataset archives, or private clinical reports.
- Never commit API keys, passwords, access tokens, or local environment files.
- Public Gradio sharing is disabled by default in the experimental application. A temporary public link can be enabled explicitly for approved, de-identified or synthetic demonstrations only; never use it for identifiable or confidential medical data.
- Use approved, de-identified research data and follow institutional requirements.

## License

No software license is declared yet. A license should be added only after confirming code ownership and the licensing status of every included asset. Dataset licenses remain separate from the project code.

## Acknowledgements

Dataset publications, official access pages, and current data-use notes are collected in [REFERENCES.md](REFERENCES.md). Cite the specific dataset task/release used in any report or presentation.
