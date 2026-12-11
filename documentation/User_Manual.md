# User Manual

**Application:** Medical AI — Flexible MRI Reconstruction & Analysis

> Research/education use only. The application does not diagnose disease, recommend treatment, or infer tumor segmentation from ordinary MRI images.

## 1. Application overview

The interface detects the uploaded input profile and selects the matching processing path. It displays MRI views and 3D visualizations, calculates segmentation-derived measurements only when compatible masks are supplied, and generates a PDF report plus a ZIP package of outputs.

## 2. Supported input profiles

| Input profile | Required input | Available outputs |
|---|---|---|
| Segmentation-enabled UCSF longitudinal ZIP | One case per ZIP, both FLAIR timepoints and both segmentation masks. Other modality pairs may be included. | Selected-modality views, mask-derived region volumes, Dice/Jaccard, centroids, connected components, supported surface distances, temporal change classes, PDF and ZIP. |
| FLAIR-only UCSF longitudinal ZIP | Both FLAIR timepoint NIfTI volumes. Segmentation masks are not both present. | FLAIR comparison, compatible supplied subtraction image, approximate 3D foreground comparison and a limited report. No mask-derived tumor metrics. |
| Single 3D NIfTI | One `.nii` or `.nii.gz` volume, directly or in a ZIP containing one NIfTI volume. | Axial/coronal/sagittal views, intensity-derived 3D visualization, NIfTI export and report. |
| 2D MRI slice stack | One ZIP containing one image series, or multiple image files selected together. | 3D stack reconstruction, orthogonal views, intensity-derived visualization and NIfTI export. Tumor segmentation is not inferred. |

## 3. UCSF file naming

The longitudinal UCSF profile detects the case identifier from a filename ending in `_time1_flair.nii.gz`. The expected naming pattern is:

| File pattern | Meaning |
|---|---|
| `{ID}_time1_flair.nii.gz` | Timepoint 1 FLAIR |
| `{ID}_time2_flair.nii.gz` | Timepoint 2 FLAIR |
| `{ID}_time1_seg.nii.gz` | Timepoint 1 segmentation mask |
| `{ID}_time2_seg.nii.gz` | Timepoint 2 segmentation mask |
| `{ID}_time1_t1.nii.gz`, `_t1ce.nii.gz`, `_t2.nii.gz` | Additional timepoint 1 modalities, when available |
| `{ID}_time2_t1.nii.gz`, `_t1ce.nii.gz`, `_t2.nii.gz` | Additional timepoint 2 modalities, when available |
| `{ID}_flair_subtraction.nii.gz` | Optional FLAIR subtraction image, when geometry-compatible |

Upload one case per ZIP. Avoid exposing case identifiers in screenshots or public examples.

## 4. Upload a UCSF longitudinal ZIP

1. Open the Gradio interface and select the case ZIP in the upload control.
2. Choose FLAIR, T1, T1ce or T2 from the modality selector.
3. If the selected modality is not available at both timepoints, the application falls back to FLAIR and records a notice.
4. Upload triggers processing automatically. You can also select **Run / Re-run analysis** after changing the modality.
5. Open **Input Validation** and review required files and warnings about absent masks, unavailable modalities or optional subtraction data.
6. Open **MRI Reconstruction** to inspect axial, coronal and sagittal views.
7. Open **3D Visualization** to rotate and inspect the 3D result.
8. Open **Temporal Metrics** only when both segmentation masks are supplied.
9. Open **Reports & Downloads** to download the PDF and complete ZIP package.

## 5. Upload a FLAIR-only UCSF ZIP

A FLAIR-only ZIP contains two FLAIR timepoint volumes and may include a compatible FLAIR subtraction volume. It does not require the other MRI modalities or segmentation masks.

Without both segmentation masks, the application does not calculate tumor-region volumes, Dice, Jaccard, segmentation centroids, or segmentation-derived temporal change classes. An intensity difference is not a tumor mask and must not be described as detected progression.

## 6. Upload a single NIfTI volume

1. Select one `.nii` or `.nii.gz` file, or a ZIP containing exactly one NIfTI volume.
2. The application loads the 3D volume and uses its NIfTI affine for orientation and voxel spacing.
3. Review the orthogonal views and intensity-derived 3D visualization.
4. Download the reconstructed NIfTI and report from **Reports & Downloads**.

## 7. Upload ordinary 2D MRI slices

1. Prepare one timepoint/series only. Select a ZIP containing PNG, JPG/JPEG, TIFF or BMP slices, or multi-select the images in the file upload control.
2. Use naturally sortable filenames such as `slice_001.png`, `slice_002.png`, `slice_003.png`. The application sorts filenames naturally.
3. All slices must have identical pixel dimensions. Mismatched slices are rejected rather than silently resized.
4. For ZIP uploads, keep one slice series in one folder. Do not mix folders or separate scan series.
5. Enter in-plane pixel spacing and slice spacing in millimetres when known from source metadata.
6. If spacing is unknown, leave the fields blank. The application uses voxel-index units and warns that physical scale is unavailable.
7. Review the reconstructed orthogonal views and intensity-derived 3D visualization.

A stack of ordinary image files does not guarantee anatomical orientation, inter-slice position or calibrated spacing unless that information is supplied. Do not use guessed spacing for quantitative or clinical measurement.

## 8. UCSF segmentation labels

| Label | Region |
|---:|---|
| 0 | Background |
| 1 | Tumor necrosis |
| 2 | Edema |
| 3 | Enhancing tumor |
| 4 | Resection cavity |

These labels are read from the supplied masks. The application does not generate them.

## 9. Understanding outputs

| Output | Description |
|---|---|
| MRI orthogonal views | Axial, coronal and sagittal slices for the selected input |
| 3D visualization | Interactive Plotly visualization |
| Reconstructed NIfTI | Selected MRI volume or reconstructed image stack in NIfTI format |
| Temporal change map | For mask-enabled UCSF mode: 0 neither, 1 persistent same label, 2 new, 3 resolved, 4 label transition |
| Region metrics CSV | For mask-enabled mode: volumes, Dice/Jaccard, centroids, connected components and supported surface metrics |
| PDF report | Summary, validation details, metrics available for the input profile, figures and limitations |
| Complete analysis ZIP | All generated outputs for the processed input |

## 10. Troubleshooting

| Issue | What to check |
|---|---|
| Missing required UCSF FLAIR file | Confirm that case filenames follow the expected UCSF pattern. |
| Only one segmentation mask | Mask-derived longitudinal analysis is skipped unless both timepoint masks are present. |
| No tumor metric tables | Expected for FLAIR-only, single-NIfTI and ordinary slice-stack profiles. |
| 3D shell does not look like a clinical brain model | The shell is an approximate intensity-derived foreground envelope, not a validated brain-extraction model. |
| Centroid or surface metric is N/A | The relevant mask may be empty, or geometry may not support that distance calculation. |
| Download controls are empty | Confirm processing completed and check the Colab output for a post-processing or file-server error. |

## 11. Safe use

The application is a research/educational prototype. It must not be used as a clinical diagnostic or treatment-planning system. Use only data you are authorized to process.

Local Gradio access is the default. Public Gradio sharing is an explicit opt-in and is not a secured production service. Enable it only for approved, de-identified or synthetic demonstration data.
