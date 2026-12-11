# Technical Documentation

**Project:** Medical AI — 2D-to-3D Medical Reconstruction and Longitudinal MRI Analysis  
**Application:** Flexible MRI Reconstruction & Analysis  
**Runtime:** Google Colab / Python / Gradio

> The current implementation is a notebook-first image-processing and analysis prototype. It does not train or run a learned tumor-detection or tumor-segmentation model.

## 1. System scope

The application detects the uploaded input profile and routes data through the matching reconstruction and analysis path. The primary longitudinal workflow consumes UCSF-style NIfTI MRI volumes and optional segmentation masks. Other paths support a FLAIR-only longitudinal pair, one 3D NIfTI volume, or a 2D image stack.

## 2. High-level architecture

| Layer | Components | Responsibility |
|---|---|---|
| User interface | Gradio Blocks, File, Dropdown, Number, Tabs, Image, Plot, Dataframe | Upload handling, modality selection, profile controls, visualization and downloads |
| Input handling | ZIP validation, safe extraction, filename detection, NIfTI/image readers | Identify profile, validate file type, prevent unsafe archive extraction and check dimensions |
| Volume preparation | NiBabel, NumPy, Pillow, SimpleITK, pydicom | Load NIfTI/DICOM data or assemble ordered 2D image slices into a 3D array |
| Image processing | SciPy, scikit-image, Matplotlib | Foreground extraction, morphology, connected components, slice views and surface meshes |
| Longitudinal analysis | NumPy, pandas, SciPy | Mask volumes, overlap scores, centroid coordinates, region changes, transition maps and surface distances |
| Visualization | Plotly, Matplotlib | Interactive 3D surfaces and static orthogonal/temporal plots |
| Reporting | ReportLab, pandas, NiBabel | PDF report, CSV/JSON summaries, NIfTI output and ZIP packaging |

See [../architecture/README.md](../architecture/README.md) for Mermaid architecture and workflow diagrams.

## 3. Input profile detection

### 3.1 Segmentation-enabled UCSF longitudinal ZIP

The case identifier is detected using a filename matching `{ID}_time1_flair.nii.gz`. Both FLAIR timepoints are required. When both segmentation masks are present, mask-derived metrics and temporal classes are enabled. Additional T1, T1ce and T2 modality pairs are used when both timepoints exist. The requested modality falls back to FLAIR when the pair is unavailable.

The selected MRI pair and supplied masks are checked for 3D shape and affine compatibility. Segmentation values must be integer labels in the UCSF set 0–4. Optional FLAIR subtraction data are loaded for display only when present and compatible with the selected geometry.

### 3.2 FLAIR-only UCSF longitudinal ZIP

This profile requires two FLAIR NIfTI volumes but does not require T1/T1ce/T2 modalities or segmentation masks. A compatible FLAIR subtraction volume is used for comparative display when supplied.

The application can display a 3D foreground comparison and FLAIR/subtraction figures. It intentionally omits tumor volumes, Dice/Jaccard, segmentation centroids and mask-derived temporal classes because no pair of masks is available.

### 3.3 Single 3D NIfTI

A single `.nii` or `.nii.gz` volume is loaded with NiBabel. The NIfTI affine provides the coordinate transform and voxel-spacing metadata. The app creates orthogonal views, an intensity-derived 3D visualization and a reconstructed NIfTI export. No temporal analysis is available for a single scan.

### 3.4 2D image slice stack

The app accepts PNG, JPG/JPEG, TIFF and BMP slices either as a ZIP containing one image series or as multiple selected files. Filenames are naturally sorted, and all slices must have identical pixel dimensions. The arrays are stacked along the third axis.

The user may provide in-plane pixel spacing and slice spacing. If spacing is missing, unit voxel values are used and physical scale is marked unavailable. Multi-folder ZIP inputs are rejected to avoid silently combining different series.

## 4. Validation and geometry

- ZIP integrity is checked before extraction.
- Archive paths are checked to prevent path traversal during extraction.
- Duplicate NIfTI basenames are rejected.
- NIfTI files must be 3D and contain finite values.
- Required longitudinal volumes are checked for matching dimensions and affine metadata.
- Segmentation masks are checked for integer values and labels 0–4 only.
- Ordinary image slices must have consistent dimensions and at least two slices.

**Registration caveat:** Matching matrix dimensions and affine metadata are compatibility checks; they do not establish that two scans are anatomically registered. Centroid displacement and surface distances require anatomically aligned scans in a shared physical space.

## 5. Segmentation label semantics

| Value | Region |
|---:|---|
| 0 | Background |
| 1 | Tumor necrosis |
| 2 | Edema |
| 3 | Enhancing tumor |
| 4 | Resection cavity |

## 6. Volumetric and overlap calculations

For NIfTI inputs, voxel volume is calculated from voxel spacing derived from the affine. Region volume is calculated as the number of voxels assigned to a label multiplied by voxel volume. The conversion from cubic millimetres to cubic centimetres divides by 1,000.

For a binary region at Timepoint 1 (A) and Timepoint 2 (B):

```text
Dice     = 2 × |A ∩ B| / (|A| + |B|)
Jaccard  = |A ∩ B| / |A ∪ B|
```

If both masks are empty, these overlap scores are undefined and are shown as N/A rather than zero.

## 7. Temporal change map

| Code | Class | Definition |
|---:|---|---|
| 0 | Neither | Background at both timepoints |
| 1 | Persistent same label | Non-background at both timepoints with the same label |
| 2 | New abnormality | Background at Timepoint 1 and non-background at Timepoint 2 |
| 3 | Resolved abnormality | Non-background at Timepoint 1 and background at Timepoint 2 |
| 4 | Label transition | Non-background at both timepoints, but the label differs |

The temporal class map is generated directly from the two supplied segmentation arrays. It is descriptive and does not represent a model prediction of disease progression or response.

## 8. Morphometry

- **Centroid:** mean voxel coordinate for a label mask, transformed to NIfTI world coordinates using the affine.
- **Centroid displacement:** Euclidean distance between Timepoint 1 and Timepoint 2 centroids.
- **Bounding box:** minimum and maximum voxel indices for the region; dimensions are scaled by voxel spacing.
- **Connected components:** number of connected labeled components and volume of the largest component.
- **Surface distances:** symmetric average surface distance (ASSD) and 95th-percentile Hausdorff distance (HD95), when both masks are non-empty and affine axes are orthogonal.

These physical distances still require validated alignment of the two scans to a common physical space.

## 9. 3D rendering

3D surfaces are extracted using Marching Cubes from binary foreground or temporal-class masks. Plotly Mesh3d provides interactive rotation and zoom.

- In segmentation-enabled mode, the display includes a translucent approximate MRI foreground envelope, colored temporal-change surfaces and centroids of supplied label-3 enhancing-tumor masks.
- In FLAIR-only mode, the 3D view compares approximate foreground surfaces for the two scans.
- For a single scan or ordinary image stack, the 3D visualization is intensity-derived only.

**Brain-envelope limitation:** The outer shell is derived from an intensity threshold, connected-component filtering and morphological fill/smoothing. It is not a validated brain-extraction or skull-stripping algorithm and may include non-brain foreground or omit anatomy.

## 10. Outputs and storage

| Output | Format | Availability |
|---|---|---|
| Orthogonal MRI views | PNG | All supported profiles |
| Interactive 3D view | HTML (Plotly) | All supported profiles |
| Reconstructed MRI volume | NIfTI (.nii.gz) | Single-volume/stack input or selected pair for longitudinal input |
| Temporal change classes | NIfTI (.nii.gz) | Segmentation-enabled longitudinal profile |
| Region metrics and centroids | CSV | Segmentation-enabled longitudinal profile |
| Label transition matrix | CSV | Segmentation-enabled longitudinal profile |
| PDF report | PDF | All successful profiles; content depends on available inputs |
| Complete package | ZIP | All generated artifacts for the processed profile |

## 11. Runtime and deployment

The delivered notebook is designed for Google Colab. It installs missing Python packages and launches Gradio with public sharing disabled by default. Public sharing can be explicitly enabled for approved, de-identified or synthetic demonstrations only.

The output directory is configured as an allowed Gradio file-serving path so generated report and ZIP artifacts can be downloaded. A persistent, authenticated, privacy-controlled deployment is outside the current notebook workflow and requires separate infrastructure and security work.

## 12. Verification status and known limitations

| Area | Status |
|---|---|
| Previously inspected longitudinal case | Earlier Step 1–4 notebooks produced quantitative outputs, morphometry, 3D temporal visualization and a report. Re-run the latest flexible notebook to validate the final consolidated version. |
| FLAIR-only archive profile | Archive inspection confirmed two FLAIR timepoints and a subtraction volume without segmentation masks or T1/T1ce/T2 pairs. End-to-end acceptance of the latest flexible notebook remains required. |
| 2D image stacks | Input handling and reconstruction path are implemented. A representative slice stack still needs end-to-end acceptance testing, including spacing and orientation checks. |
| Gradio image rendering | A previous Matplotlib/WebP post-processing failure was addressed by returning saved RGB PNG files through an Image component. Re-test in the target Colab/Gradio runtime. |
| Clinical validity | Not clinically validated. Do not interpret as diagnostic or treatment-response software. |

See [../tests/README.md](../tests/README.md) for the remaining acceptance matrix.

## 13. Dependencies and core APIs

| Package | Role |
|---|---|
| Gradio | Web interface and upload/download components |
| NiBabel | NIfTI input/output and affine handling |
| NumPy, pandas | Arrays, masks, calculations and tabular exports |
| SciPy | Morphology, connected components and distance transforms |
| scikit-image | Marching Cubes mesh extraction |
| SimpleITK, pydicom | DICOM image-series support in the separate reconstruction notebook |
| Matplotlib, Plotly | 2D figures and interactive 3D meshes |
| Pillow | 2D image-slice ingestion and RGB PNG conversion |
| ReportLab | PDF report generation |
