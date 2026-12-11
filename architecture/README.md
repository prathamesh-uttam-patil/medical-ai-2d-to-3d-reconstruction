# System architecture and processing workflow

## Scope

The project is a notebook-first research/education pipeline. The notebooks and Gradio app operate on user-supplied MRI volumes, slice stacks, and (where available) segmentation masks. The current implementation is not a trained tumor-detection or tumor-segmentation model.

## High-level system architecture

```mermaid
flowchart TD
    U[Researcher / User] --> UI[Google Colab Notebook or Gradio UI]
    UI --> IN[Input upload]
    IN --> VAL[File and profile validation]
    VAL --> META[Read image geometry and spacing]
    META --> ROUTER{Detected input profile}

    ROUTER -->|Longitudinal ZIP + masks| LONG[Longitudinal mask workflow]
    ROUTER -->|FLAIR-only ZIP| FLAIR[FLAIR image comparison]
    ROUTER -->|Single NIfTI| VOL[Single-volume visualization]
    ROUTER -->|2D image stack| STACK[Slice ordering and 3D stacking]

    LONG --> MET[Volumes, Dice/Jaccard, morphometry]
    LONG --> CHG[Temporal label-change map]
    FLAIR --> FV[FLAIR previews and comparison]
    VOL --> VV[Orthogonal views and intensity rendering]
    STACK --> SV[Orthogonal views and intensity rendering]

    MET --> VIZ[2D / 3D visualization]
    CHG --> VIZ
    FV --> VIZ
    VV --> VIZ
    SV --> VIZ

    VIZ --> REP[PDF report and downloadable result package]
```

## Input-to-output workflow

```mermaid
flowchart TD
    A[Select input files] --> B{Input format}
    B -->|NIfTI pair and masks| C[Validate timepoint files, labels, shape and affine]
    B -->|FLAIR timepoints only| D[Validate FLAIR files; no mask metrics]
    B -->|Single NIfTI| E[Load volume and spatial metadata]
    B -->|2D image stack| F[Natural-sort slices; check dimensions and spacing]
    C --> G[Calculate mask-derived longitudinal metrics]
    D --> H[Image-only FLAIR comparison]
    E --> I[Orthogonal image views and 3D intensity visualization]
    F --> J[Stack slices into a volume and export NIfTI]
    G --> K[Temporal change visualization]
    H --> L[Image comparison visualization]
    I --> M[Single-scan visualization]
    J --> N[Slice-stack visualization]
    K --> O[Report and export]
    L --> O
    M --> O
    N --> O
```

## Reusable Python source layer

The initial reusable package is under `src/medical_ai/`. It provides tested functions for mask overlap and volume calculations, temporal change codes, affine-based centroids, and safe ZIP extraction. These utilities are an extracted/tested core layer; the standalone notebooks and experimental Gradio cell have not yet been fully refactored to call every package function.

## Processing modules

| Module | Responsibility | Important constraint |
|---|---|---|
| Input validation | Detect supported profile and required files | Missing masks mean no mask-derived measurements |
| Geometry handling | Read image shape, affine, voxel spacing and orientation | Equal shape/affine alone does not establish anatomical registration |
| 2D-to-3D reconstruction | Stack ordered 2D slices into a volume | Slice order and physical spacing must be correct |
| Longitudinal analysis | Compare supplied timepoint masks | Computes comparisons; does not predict labels |
| Morphometry | Centroids, bounding boxes, components and surface distances | Physical distances require validated common-space registration |
| Temporal visualization | Render persistent/new/resolved/transition regions | Change labels are derived from input masks |
| Reporting | Export figures, metrics and PDF/ZIP outputs | Reports are descriptive research outputs, not clinical interpretations |

## Data-flow and privacy

- Raw datasets are obtained separately from their official providers.
- Uploaded archives are processed inside the active notebook/runtime.
- Public repository contents must not contain raw MRI data, segmentation masks, identifiable reports, access tokens or private data.
- Public Gradio sharing is disabled by default in the experimental app. If explicitly enabled for a demonstration, use approved de-identified or synthetic inputs only.
