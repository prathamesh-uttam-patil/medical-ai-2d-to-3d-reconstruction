# Validation and test checklist

There is no automated unit-test suite or CI workflow in this repository yet. The following is the manual acceptance matrix required before describing the app as fully validated.

## Input-profile acceptance matrix

| Profile | Test input | Expected behavior | Current status |
|---|---|---|---|
| Longitudinal UCSF ZIP with masks | Authorized, de-identified case with both timepoints and masks | Validate required files and geometry; calculate mask-derived label volumes and overlap metrics; produce visualizations/report | One prior case was run through the earlier Step 1–4 notebooks; final flexible app still needs end-to-end acceptance |
| FLAIR-only longitudinal ZIP | Archive with two FLAIR timepoints and subtraction image, no masks | Display image comparison; do not show mask-derived tumor volumes, Dice/Jaccard, or label-change maps | Archive contents inspected; latest app runtime acceptance pending |
| Single 3D NIfTI | A small de-identified or synthetic 3D NIfTI volume | Load geometry, show orthogonal views and 3D intensity visualization | Pending |
| 2D image slice stack | Authorized test series with known slice order and spacing | Validate consistent dimensions, naturally order file names, reconstruct volume and indicate units correctly | Pending |

## Output checks

- [ ] MRI preview image renders in Gradio.
- [ ] 3D visualization renders without component errors.
- [ ] PDF report opens and has the expected figures and tables.
- [ ] Downloadable ZIP opens and contains expected outputs.
- [ ] JSON/CSV outputs parse and match the displayed summary.
- [ ] Voxel-based measurements are not labelled as mm or cm³.
- [ ] Centroid and surface-distance values are qualified by registration status.
- [ ] Missing masks cause mask-derived metrics to be omitted, not fabricated.
- [ ] Application runs in a clean Colab runtime without relying on stale files from a prior run.

## Security and robustness checks

- [ ] ZIP path traversal entries are rejected before extraction.
- [ ] Invalid/corrupt archives are rejected with a clear error.
- [ ] Archives containing no supported image files are rejected.
- [ ] Multiple patient/case archives are not mixed.
- [ ] Public Gradio sharing remains disabled unless explicitly enabled by the operator.
- [ ] Only de-identified or synthetic data are used in public demonstrations.

## CI / automation

When processing code is extracted into importable Python modules, add automated tests for filename/profile detection, geometry validation, label-volume calculations, overlap metrics, change-map mapping, and ZIP extraction safety. Add a GitHub Actions workflow to run those tests and a notebook JSON/syntax smoke test on each pull request.

Do not add a green CI badge or claim automated tests pass until the workflow exists and has actually run.
