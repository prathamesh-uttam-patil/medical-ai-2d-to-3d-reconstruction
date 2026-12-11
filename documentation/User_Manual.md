# User Manual

<PARSED TEXT FOR PAGE: 1 / 4>
MEDICAL AI / PROJECT DOCUMENTATION

MEDICAL AI

User Manual
Operating the Flexible MRI Reconstruction & Analysis interface

 Project                    AI-Driven 2D-to-3D Medical Reconstruction and Intelligent Volumetric Abnormality Mapping
                            with Temporal Analysis

 Application                Medical AI - Flexible MRI Reconstruction & Analysis

 Document date              7 December 2026

1. Application overview
The Medical AI interface accepts several MRI input profiles and selects the processing path based on the files
provided. The application displays available MRI views and 3D visualizations, calculates segmentation-
derived measurements only when both timepoint masks are available, and generates a PDF report and a ZIP
package of outputs.

2. Supported input profiles
 Profile                                   Required input                                 What the app provides

                                                                                          Selected-modality views, segmentation-
                                           A patient ID filename pattern plus both        based 3D temporal overlay, region
 Segmentation-enabled UCSF longitudinal    FLAIR timepoints and both segmentation         volumes, Dice/Jaccard, centroids,
 ZIP                                       masks. Other modality pairs may also be        connected components, surface distances
                                           present.                                       where supported, change classes, PDF and
                                                                                          ZIP.

                                                                                          T1/T2 FLAIR comparison, supplied FLAIR
                                           Both timepoint FLAIR NIfTI volumes.            subtraction display when compatible, 3D
 FLAIR-only UCSF longitudinal ZIP
                                           Segmentation masks are not both present.       foreground comparison and a limited
                                                                                          report. No mask-derived tumor metrics.

                                                                                          Axial/coronal/sagittal views, intensity-
                                           One .nii or .nii.gz volume, directly or in a
 Single 3D NIfTI                                                                          derived 3D surface, reconstructed NIfTI
                                           ZIP containing one NIfTI volume.
                                                                                          export and report.

                                                                                          3D stack reconstruction, orthogonal views,
                                           One ZIP containing one image series, or
 2D MRI slice stack                                                                       intensity-derived surface and NIfTI export.
                                           multiple image files selected together.
                                                                                          Tumor segmentation is not inferred.

3. UCSF file naming
The longitudinal UCSF profile detects the case identifier from a file ending in _time1_flair.nii.gz. File names follow the pattern `{ID}_time1_flair.nii.gz`. Upload one case per ZIP and avoid exposing identifiers in screenshots or public examples.

                                                                                                          Project documentation • 1
<PARSED TEXT FOR PAGE: 2 / 4>
MEDICAL AI / PROJECT DOCUMENTATION

 File pattern                                                Meaning

 {ID}_time1_flair.nii.gz                                     Timepoint 1 FLAIR MRI.

 {ID}_time2_flair.nii.gz                                     Timepoint 2 FLAIR MRI.

 {ID}_time1_seg.nii.gz                                       Timepoint 1 segmentation mask.

 {ID}_time2_seg.nii.gz                                       Timepoint 2 segmentation mask.

 {ID}_time1_t1.nii.gz / _t1ce.nii.gz / _t2.nii.gz            Additional Timepoint 1 modalities when available.

 {ID}_time2_t1.nii.gz / _t1ce.nii.gz / _t2.nii.gz            Additional Timepoint 2 modalities when available.

 {ID}_flair_subtraction.nii.gz                               Optional FLAIR subtraction image, if geometry-compatible.

4. Upload a UCSF longitudinal ZIP
1. Open the Gradio page and choose the patient ZIP in the upload control.
2. For NIfTI inputs, choose FLAIR, T1, T1ce or T2 from the modality selector. If the selected modality is not
    available at both timepoints, the app falls back to FLAIR and records a notice.
3. Upload triggers processing automatically. You can also click Run / Re-run analysis after changing the
   modality.
4. Open Input Validation and confirm that required files passed. Review any warning about absent masks,
   unavailable modalities or optional subtraction data.
5. Open MRI Reconstruction to inspect axial, coronal and sagittal views.
6. Open 3D Visualization to rotate and inspect the 3D surface.
7. Open Temporal Metrics and Centroids if both segmentation masks were supplied.
8. Open Reports & Downloads and use the file controls to download the PDF and complete ZIP package.

5. Upload a FLAIR-only UCSF ZIP
A FLAIR-only ZIP can contain the two FLAIR timepoints and an optional FLAIR subtraction volume, without
the four additional MRI modalities or segmentation masks. The app compares the two scans and can use the
compatible supplied subtraction volume for the comparison image.

  Expected limitation
  Without both segmentation masks, the application does not calculate tumor-region volumes, Dice, Jaccard,
  segmentation centroids, or segmentation-derived temporal change classes. An intensity difference is not a tumor mask
  and must not be described as detected progression.

6. Upload a single NIfTI volume
1. Select one .nii or .nii.gz file, or a ZIP containing exactly one NIfTI volume.
2. The app loads the 3D volume and uses its NIfTI affine for orientation and voxel spacing.
3. Review the orthogonal views and intensity-derived 3D surface.
4. Download the reconstructed NIfTI and report from Reports & Downloads.

                                                                                                   Project documentation • 2
<PARSED TEXT FOR PAGE: 3 / 4>
MEDICAL AI / PROJECT DOCUMENTATION

7. Upload ordinary 2D MRI slices
1. Prepare one timepoint/series only. Select a ZIP containing PNG, JPG/JPEG, TIFF or BMP slices, or multi-select
    the images in the Gradio file upload control.
2. Use naturally sortable filenames such as slice_001.png, slice_002.png, slice_003.png. The app sorts filenames
   naturally.
3. All slices must have the same pixel dimensions. The app does not silently resize mismatched slices.
4. For ZIP uploads, keep one slice series in a single folder; do not mix separate folders or scan series.
5. Enter in-plane pixel spacing and slice spacing in millimetres if known from the source metadata.
6. If spacing is unknown, leave the fields blank. The application will use voxel-index units and warn that
    physical measurements are unavailable.
7. Review the reconstructed orthogonal views and intensity-derived 3D surface.

 Slice-stack limitation
 A stack of ordinary image files has no guaranteed anatomical orientation, inter-slice position, or calibrated spacing
 unless that information is supplied. Do not use guessed spacing for clinical or quantitative measurement.

8. Understanding the UCSF labels
 Label                                    Region                                      Meaning in the supplied mask

 0                                        Background                                  Voxels outside labeled regions.

 1                                        Tumor necrosis                              Necrosis label.

 2                                        Edema                                       Edema label.

 3                                        Enhancing tumor                             Enhancing tumor label.

 4                                        Resection cavity                            Resection cavity label.

9. Understanding outputs
 Output                                                        Description

 MRI orthogonal views PNG                                      Axial, coronal and sagittal slices for the selected input.

 3D visualization HTML                                         Interactive 3D Plotly visualization; open in a modern browser.

                                                               Selected MRI volume or reconstructed image stack in NIfTI
 Reconstructed NIfTI
                                                               format.

                                                               For mask-enabled UCSF mode: 0 neither, 1 persistent same
 Temporal change map NIfTI
                                                               label, 2 new, 3 resolved, 4 label transition.

                                                               Volumes, Dice/Jaccard, centroid displacement, connected
 Region metrics CSV
                                                               components and surface metrics when mask-enabled.

                                                               Summary, validation details, metrics available for the profile,
 PDF report
                                                               figures and limitations.

 Complete analysis ZIP                                         All generated outputs for the processed input.

                                                                                                        Project documentation • 3
<PARSED TEXT FOR PAGE: 4 / 4>
MEDICAL AI / PROJECT DOCUMENTATION

10. Troubleshooting
 Issue                                                   What to check

                                                         Confirm patient ID and filenames exactly follow the expected
 Missing required UCSF FLAIR file
                                                         UCSF pattern.

                                                         The app skips mask-derived temporal analysis unless both
 Only one segmentation mask
                                                         timepoint masks are present.

                                                         Expected for FLAIR-only, single-NIfTI and ordinary slice-stack
 No tumor metric tables
                                                         profiles.

                                                         The shell is an approximate intensity-derived foreground
 3D shell does not look like a clinical brain model
                                                         envelope, not a validated brain extraction model.

                                                         The relevant mask may be empty, or the affine geometry may
 Centroid or surface metric is N/A
                                                         not support the distance calculation.

                                                         Confirm processing completed and check the Colab output for
 Download controls are empty
                                                         a postprocessing or file-server error.

11. Safe use
The application is a research/educational prototype. It must not be used as a clinical diagnostic or treatment-
planning system. Use only data that you are authorized to process. The application uses local Gradio access by default. A temporary public Gradio share link is an explicit opt-in and is not a
secured production service; enable it only for approved, de-identified or synthetic demonstration data.

                                                                                              Project documentation • 4
