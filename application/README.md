# Application

The application has two entry points:

- `medical_ai_app.py` — extracted Python runner for local Python 3.12+ environments.
- `experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb` — one-cell Google Colab notebook.

Install the pinned direct dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
python application/medical_ai_app.py
```

The runner writes outputs to `Medical_AI_Flexible_Results/` by default. Set `MEDICAL_AI_OUTPUT_DIR` to use a different directory. Public Gradio sharing is disabled by default.

**Status: experimental.** The notebook version received a syntax check and an RGB PNG preview-export smoke test, but complete end-to-end acceptance tests for all supported input profiles remain outstanding. The Python runner is an extracted mirror of the notebook's executable cell; CI validates its Python syntax but does not yet exercise the full UI.

Supported input profiles:
- Longitudinal UCSF ZIP archives with compatible segmentation masks.
- FLAIR-only longitudinal UCSF ZIP archives for image-level comparison.
- A single 3D NIfTI volume.
- An ordered 2D image-slice stack.

Do not use a public Gradio share link for confidential or identifiable medical data.
