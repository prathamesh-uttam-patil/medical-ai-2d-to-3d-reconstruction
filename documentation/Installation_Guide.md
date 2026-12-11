# Installation & Setup Guide

**Application:** Medical AI — Flexible MRI Reconstruction & Analysis  
**Runtime:** Google Colab with a Gradio interface  
**Current application notebook:** `application/experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb`

> This is a research/education prototype, not a clinical diagnostic system. Use only data you are authorized to process. Do not use public Gradio sharing with identifiable or confidential medical data.

## 1. Prerequisites

- Google account with access to Google Colab.
- Modern desktop browser and stable internet connection.
- The current application notebook from this repository.
- An authorized, de-identified or synthetic MRI input in one of the supported formats.
- Sufficient runtime memory for the selected volume. A GPU is not required for the current visualization and mask-comparison workflow.

## 2. Open the notebook

1. Open [Google Colab](https://colab.research.google.com/).
2. Select **File → Upload notebook**.
3. Upload `application/experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb` from this repository.
4. Confirm that the notebook has an introductory Markdown cell and one main executable cell.
5. For a clean run, disconnect and delete any prior Colab runtime before launching this version.

## 3. Install dependencies and launch

1. Run the main executable cell from top to bottom.
2. The cell checks for required Python packages and installs missing packages.
3. Wait for the setup-complete message.
4. The application launches with public sharing disabled by default.

### Accessing the Gradio interface

In a local Python environment, open the local Gradio URL printed in the console.

Hosted Google Colab may require a temporary public Gradio URL for browser access. To enable it, change this setting in the application code cell before running:

```python
ENABLE_PUBLIC_GRADIO_SHARE = True
```

**Only enable public sharing for synthetic or approved, de-identified demonstration data.** Anyone who obtains the temporary share URL may be able to access the running interface. The URL is temporary and is not an authenticated production service. Never upload identifiable or confidential patient data through a public share link.

Keep the Colab runtime active while using the interface. Stopping the runtime terminates the session.

## 4. Dependencies

The application installs its core dependencies when they are missing. The repository-level `requirements.txt` includes libraries used across the notebooks.

| Library | Purpose |
|---|---|
| Gradio | Web interface, upload controls, results tabs and downloads |
| NiBabel | Read and write NIfTI volumes and affine metadata |
| NumPy / pandas | Numerical operations, masks and measurement tables |
| Matplotlib | Orthogonal MRI views, overlays, charts and report figures |
| Plotly | Interactive 3D visualization |
| SciPy | Morphology, connected components and distance transforms |
| scikit-image | Marching Cubes surface extraction |
| Pillow | Read 2D image slices and export RGB previews |
| ReportLab | Generate PDF reports |
| SimpleITK / pydicom | Used by the separate DICOM reconstruction notebook |

Install the repository dependencies in a Python 3.12+ environment with:

```bash
pip install -r requirements.txt
```

Direct dependency versions are pinned in `requirements.txt`. The current pins target Python 3.12+. Transitive dependencies are still resolved by pip, so the file is not a hash-locked environment.

## 5. Confirm the application is ready

- The Gradio page loads and displays the Medical AI title and supported input descriptions.
- The upload control accepts the intended file type.
- The modality selector is visible for UCSF NIfTI inputs.
- Pixel-spacing and slice-spacing fields are available for ordinary 2D image stacks.
- The results tabs appear: **Input Validation**, **MRI Reconstruction**, **3D Visualization**, **Temporal Metrics**, and **Reports & Downloads**.

## 6. Troubleshooting

| Symptom | Suggested action |
|---|---|
| No Gradio URL appears | Check the Colab output for package-installation or launch errors. In hosted Colab, enable the public share option only for approved de-identified or synthetic demo data. |
| An old interface appears | Disconnect/delete the old runtime and launch the current notebook in a fresh runtime. |
| Upload is rejected | Check that the archive contains one supported profile and uses the expected filenames and file formats. |
| A modality is unavailable | The app uses FLAIR if the requested modality pair is not present at both timepoints. |
| Downloads are missing | Check the Reports & Downloads tab and Colab output for a post-processing or file-serving error. |
| A 2D stack has unknown scale | Enter correct pixel and slice spacing from source metadata. Do not guess these values. |

## 7. Reproducibility

For a clean demonstration, start a fresh runtime, open the current application notebook, run its executable cell, and upload one input profile. Avoid running multiple copies of the app in the same runtime.

## 8. Run the Python application locally

The repository also includes `application/medical_ai_app.py`, an executable Python runner extracted from the current Gradio notebook.

1. Use Python 3.12 or newer.
2. From the repository root, install the pinned direct dependencies:

```bash
python -m pip install -r requirements.txt
```

3. Launch the app:

```bash
python application/medical_ai_app.py
```

4. Open the local Gradio URL printed in the terminal. Public sharing is disabled by default.

The app writes outputs to `Medical_AI_Flexible_Results/` under the current working directory. Set the `MEDICAL_AI_OUTPUT_DIR` environment variable to choose another location. The Python runner and Colab notebook currently contain mirrored application logic; keep them synchronized when making future changes.
