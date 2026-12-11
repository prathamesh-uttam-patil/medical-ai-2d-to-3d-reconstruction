# Technical Documentation

<PARSED TEXT FOR PAGE: 1 / 5>
MEDICAL AI / PROJECT DOCUMENTATION

MEDICAL AI

Technical Documentation
Architecture, processing logic, data structures and implementation limits

 Project                 AI-Driven 2D-to-3D Medical Reconstruction and Intelligent Volumetric Abnormality Mapping
                         with Temporal Analysis

 Application             Medical AI - Flexible MRI Reconstruction & Analysis

 Document date           7 December 2026

1. System scope
The application is a Colab-hosted Python workflow with a Gradio interface. It detects the uploaded input
profile and routes the data through the matching reconstruction and analysis path. The primary longitudinal
workflow consumes UCSF-style NIfTI MRI volumes and optional segmentation masks. Other paths support a
FLAIR-only longitudinal pair, one 3D NIfTI volume, or a 2D image stack.

2. High-level architecture
 Layer                                  Components                                  Responsibility

                                                                                    Upload handling, modality selection,
                                        Gradio Blocks, File, Dropdown, Number,
 User interface                                                                     input profile controls, visualization and
                                        Tabs, Image, Plot, Dataframe
                                                                                    downloads.

                                                                                    Identify profile, prevent unsafe archive
                                        ZIP validation, safe extraction, filename
 Input handling                                                                     extraction, validate file type and
                                        detection, NIfTI/image readers
                                                                                    dimensions.

                                                                                    Load 3D NIfTI data or assemble ordered
 Volume preparation                     NiBabel, NumPy, Pillow
                                                                                    2D image slices into a 3D array.

                                                                                    Foreground extraction, morphology,
 Image processing                       SciPy, scikit-image, Matplotlib             connected components, slice views and
                                                                                    surface meshes.

                                                                                    Mask volumes, overlap scores, centroid
 Longitudinal analysis                  NumPy, pandas, SciPy                        coordinates, region changes, transition
                                                                                    maps and surface distances.

                                                                                    Interactive 3D surfaces and static
 Visualization                          Plotly, Matplotlib
                                                                                    orthogonal/temporal plots.

                                                                                    PDF report, CSV/JSON summaries, NIfTI
 Reporting                              ReportLab, pandas, NiBabel
                                                                                    output and ZIP packaging.

                                                                                                     Project documentation • 1
<PARSED TEXT FOR PAGE: 2 / 5>
MEDICAL AI / PROJECT DOCUMENTATION

3. Input profile detection
3.1 Segmentation-enabled UCSF longitudinal ZIP
The patient ID is detected using a filename matching the pattern {ID}_time1_flair.nii.gz. Both FLAIR timepoints
are required for a longitudinal UCSF profile. The app looks for both segmentation masks; when both are
present, mask-derived metrics and temporal classes are enabled. Additional T1, T1ce and T2 modality pairs
are used when both timepoints exist. The requested modality falls back to FLAIR when it is not available as a
pair.
The current profile validates the selected MRI pair and supplied masks for 3D shape and affine compatibility.
Segmentation values must be integer labels in the UCSF set 0-4. Optional FLAIR subtraction data are loaded for
display only when the file is present and compatible with the selected geometry.

3.2 FLAIR-only UCSF longitudinal ZIP
This profile requires the two FLAIR NIfTI volumes but not the T1/T1ce/T2 modalities or segmentation masks. A
compatible FLAIR subtraction volume is used for a comparative display when supplied. The application can
display a 3D foreground comparison and a FLAIR/subtraction figure. It intentionally omits tumor volumes,
Dice/Jaccard, segmentation centroids and mask-derived temporal classes because no pair of masks is
available.

3.3 Single 3D NIfTI
A single .nii or .nii.gz volume is loaded with NiBabel. The NIfTI affine provides the coordinate transform and
voxel spacing metadata. The app creates three orthogonal views, an intensity-derived 3D surface and a
reconstructed NIfTI export. No temporal analysis is available for a single scan.

3.4 2D image slice stack
The app accepts PNG, JPG/JPEG, TIFF and BMP slices either as a ZIP containing one image series or as multiple
selected files. Filenames are naturally sorted, and all slices must have identical pixel dimensions. The arrays
are stacked along the third axis. The user may provide in-plane pixel spacing and slice spacing. If either
spacing is missing, unit voxel values are used and physical scale is explicitly marked unavailable. Multi-folder
ZIP inputs are rejected to avoid silently combining different series.

4. Validation and geometry
     ZIP integrity is checked before extraction.
     Archive paths are checked to prevent path traversal during extraction.
     Duplicate NIfTI basenames are rejected.
     NIfTI files must be 3D and contain finite values.
     Required longitudinal volumes are checked for matching dimensions and affine metadata.
     Segmentation masks are checked for integer values and labels 0, 1, 2, 3 and 4 only.
     Ordinary image slices must have consistent dimensions and at least two slices.

    Registration caveat
    Matching matrix dimensions and affine metadata are compatibility checks. They do not establish that two scans are
    anatomically registered. Centroid displacement and surface distances require anatomically aligned scans in a shared
    physical space.

                                                                                                  Project documentation • 2
<PARSED TEXT FOR PAGE: 3 / 5>
MEDICAL AI / PROJECT DOCUMENTATION

5. Segmentation label semantics
 Value                                                         Name

 0                                                             Background

 1                                                             Tumor necrosis

 2                                                             Edema

 3                                                             Enhancing tumor

 4                                                             Resection cavity

6. Volumetric and overlap calculations
For NIfTI inputs, voxel volume is calculated from the voxel spacing derived from the affine. Region volume is
calculated as the number of voxels assigned to a label multiplied by voxel volume. The conversion from cubic
millimetres to cubic centimetres divides by 1,000.
For a binary region at Timepoint 1 (A) and Timepoint 2 (B), Dice is 2|A intersection B| / (|A| + |B|). Jaccard is
|A intersection B| / |A union B|. If both masks are empty, these overlap scores are undefined and shown as
N/A rather than zero.

7. Temporal change map
 Code                                  Class                                      Definition

 0                                     Neither                                    Background at both timepoints.

                                                                                  Non-background at both timepoints with
 1                                     Persistent same label
                                                                                  the same label.

                                                                                  Background at Timepoint 1 and non-
 2                                     New abnormality
                                                                                  background at Timepoint 2.

                                                                                  Non-background at Timepoint 1 and
 3                                     Resolved abnormality
                                                                                  background at Timepoint 2.

                                                                                  Non-background at both timepoints, but
 4                                     Label transition
                                                                                  the label differs.

The temporal class map is generated directly from the two supplied segmentation arrays. It is descriptive and
does not represent a model prediction of disease progression or response.

                                                                                                Project documentation • 3
<PARSED TEXT FOR PAGE: 4 / 5>
MEDICAL AI / PROJECT DOCUMENTATION

8. Morphometry
      Centroid: mean voxel coordinate for a label mask, transformed to NIfTI world coordinates using the
       affine.
      Centroid displacement: Euclidean distance between the Timepoint 1 and Timepoint 2 centroids.
      Bounding box: minimum and maximum voxel indices for the region; dimensions are scaled by voxel
       spacing.
      Connected components: number of connected labeled components and volume of the largest component.
      Surface distances: symmetric average surface distance (ASSD) and 95th-percentile Hausdorff distance
       (HD95), when both masks are non-empty and affine axes are orthogonal.

9. 3D rendering
3D surfaces are extracted using marching cubes from binary foreground or temporal-class masks. Plotly
Mesh3d provides interactive rotation and zoom. In segmentation-enabled mode, the display includes a
translucent approximate MRI foreground envelope, colored temporal-change surfaces and centroids of
supplied label-3 enhancing-tumor masks. In FLAIR-only mode, the 3D view compares approximate foreground
surfaces for the two scans. For a single scan or ordinary image stack, the 3D surface is intensity-derived only.

    Brain envelope limitation
    The outer shell is derived from an intensity threshold, connected-component filtering and morphological
    fill/smoothing. It is not a validated brain extraction or skull-stripping algorithm and may include non-brain foreground
    or omit anatomy.

10. Outputs and storage
    Output                                  Format                                    Availability

    Orthogonal MRI views                    PNG                                       All profiles.

    Interactive 3D view                     HTML (Plotly)                             All supported profiles.

                                                                                      All profiles; single output for single-
    Reconstructed MRI volume                NIfTI (.nii.gz)                           volume/stack input, selected pair for
                                                                                      longitudinal input.

                                                                                      Segmentation-enabled longitudinal
    Temporal change classes                 NIfTI (.nii.gz)
                                                                                      profile only.

                                                                                      Segmentation-enabled longitudinal
    Region metrics and centroids            CSV
                                                                                      profile only.

                                                                                      Segmentation-enabled longitudinal
    Label transition matrix                 CSV
                                                                                      profile only.

                                                                                      All successful profiles; content depends
    PDF report                              PDF
                                                                                      on available inputs.

                                                                                      All generated artifacts for the current
    Complete package                        ZIP
                                                                                      profile.

                                                                                                      Project documentation • 4
<PARSED TEXT FOR PAGE: 5 / 5>
MEDICAL AI / PROJECT DOCUMENTATION

11. Runtime and deployment
The delivered notebook is designed for Google Colab. It installs missing Python packages and launches Gradio
with public sharing disabled by default. Public sharing can be explicitly enabled for approved, de-identified or synthetic demonstrations only. The output directory is configured as an allowed Gradio file-serving path so that
generated report and ZIP artifacts can be downloaded. A persistent, authenticated, privacy-controlled
deployment is outside the current notebook workflow and requires separate infrastructure and security work.

12. Verification status and known limitations
 Area                                                   Status / note

                                                        A previous integrated build produced a report and
 Previously inspected longitudinal case                                quantitative outputs. Re-run the latest flexible notebook to
                                                        validate the final consolidated version.

                                                        Archive inspection confirmed two FLAIR timepoints and a
                                                        subtraction volume, but no segmentation masks or T1/T1ce/T2
 FLAIR-only archive profile
                                                        pairs. The intended profile is FLAIR-only. End-to-end
                                                        acceptance of the latest flexible notebook remains required.

                                                        Input handling and reconstruction path are implemented. A
 2D image stacks                                        representative client slice stack still needs end-to-end
                                                        acceptance testing, including spacing and orientation checks.

                                                        A previous Matplotlib/WebP postprocessing failure was
 Gradio image rendering                                 addressed by returning saved RGB PNG files through an Image
                                                        component. Re-test in the target Colab/Gradio runtime.

                                                        Not clinically validated. Do not interpret as diagnostic or
 Clinical validity
                                                        treatment-response software.

13. Dependencies and core APIs
 Package                                                Role

 gradio                                                 Web interface and upload/download components.

 nibabel                                                NIfTI input/output and affine handling.

 numpy, pandas                                          Arrays, masks, calculations and tabular exports.

 scipy                                                  Morphology, connected components and distance transforms.

 scikit-image                                           Marching Cubes mesh extraction.

 matplotlib, plotly                                     2D figures and interactive 3D meshes.

 Pillow                                                 2D image slice ingestion and RGB PNG conversion.

 reportlab                                              PDF report generation.

                                                                                              Project documentation • 5
