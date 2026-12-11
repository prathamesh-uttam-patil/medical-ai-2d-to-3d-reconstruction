# Validation and test checklist

## Automated unit tests

A small automated suite now runs through GitHub Actions on pushes and pull requests. It tests the reusable source utilities, not the entire Gradio application.

| Test file | Coverage |
|---|---|
| `test_metrics.py` | Dice, Jaccard, empty-mask behavior, mask volume and input validation |
| `test_temporal.py` | Change-map codes 0–4, counts and invalid inputs |
| `test_geometry.py` | Centroid conversion through an affine and empty masks |
| `test_io.py` | Safe ZIP extraction, path traversal rejection and corrupt ZIP handling |
| `test_notebook_structure.py` | Notebook JSON structure and absence of saved cell outputs |\n| `test_source_syntax.py` | Python AST parsing for files under `src/` and the application runner |

Run locally with Python 3.12+:

```bash
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps -e .
python -m pytest -q
```

The workflow is defined in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml). Check the GitHub **Actions** tab for the actual result of each run; do not assume a run passed merely because the workflow file exists.

## Manual end-to-end acceptance matrix

The following application checks remain separate from the automated core tests.

| Profile | Test input | Expected behavior | Current status |
|---|---|---|---|
| Longitudinal UCSF ZIP with masks | Authorized, de-identified case with both timepoints and masks | Validate required files and geometry; calculate mask-derived label volumes and overlap metrics; produce visualizations/report | Earlier Step 1–4 notebooks were run on one case; final flexible app still needs end-to-end acceptance |
| FLAIR-only longitudinal ZIP | Archive with two FLAIR timepoints and subtraction image, no masks | Display image comparison; omit mask-derived tumor volumes, Dice/Jaccard and label-change maps | Archive contents inspected; latest app runtime acceptance pending |
| Single 3D NIfTI | Small de-identified or synthetic 3D NIfTI volume | Load geometry, show orthogonal views and 3D intensity visualization | Pending |
| 2D image slice stack | Authorized test series with known slice order and spacing | Validate dimensions and order, reconstruct volume and indicate units correctly | Pending |

## Output checks

- [ ] MRI preview image renders in Gradio.
- [ ] 3D visualization renders without component errors.
- [ ] PDF report opens and has the expected figures and tables.
- [ ] Downloadable ZIP opens and contains expected outputs.
- [ ] JSON/CSV outputs parse and match the displayed summary.
- [ ] Voxel-based measurements are not labelled as mm or cm³.
- [ ] Centroid and surface-distance values are qualified by registration status.
- [ ] Missing masks cause mask-derived metrics to be omitted, not fabricated.
- [ ] Application runs in a clean Colab runtime without relying on stale files.

## Security and robustness checks

The automated ZIP utility tests reject path-traversal and symlink entries. Additional app-level checks are still required:

- [ ] Invalid archives are rejected with a clear error.
- [ ] Archives containing no supported image files are rejected.
- [ ] Multiple patient/case archives are not mixed.
- [ ] Public Gradio sharing remains disabled unless explicitly enabled by the operator.
- [ ] Only de-identified or synthetic data are used in public demonstrations.

## Test scope and limitations

A passing CI run proves only that the tests in this repository passed in the configured Python 3.12 environment. It does not demonstrate clinical validity, anatomical registration, or full Gradio end-to-end functionality.
