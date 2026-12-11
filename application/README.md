# Flexible Gradio application

The latest flexible app notebook is stored here:

`experimental/Flexible_Medical_AI_Gradio_App_v2_Image_Fix.ipynb`

**Status: experimental.** Its Python syntax was checked and an RGB PNG preview-export smoke test was performed. Complete end-to-end acceptance tests for all supported input profiles remain outstanding.

Designed for Google Colab, the application supports:
- Longitudinal UCSF ZIP archives with compatible segmentation masks.
- FLAIR-only longitudinal UCSF ZIP archives for image-level comparison.
- A single 3D NIfTI volume.
- An ordered 2D image-slice stack.

Before a stable release, test all four profiles in a clean Colab runtime, verify generated reports and downloads, pin dependencies, and review data handling. Do not use a public Gradio share link for confidential or identifiable medical data.
