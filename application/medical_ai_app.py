#!/usr/bin/env python3
"""Flexible Medical AI Gradio application.

Run from the repository root after installing requirements:
    python application/medical_ai_app.py

The script mirrors the executable cell in the experimental Colab notebook.
It is a research/education prototype, not a clinical diagnostic application.
Set MEDICAL_AI_OUTPUT_DIR to choose a different output directory.
Public Gradio sharing is disabled by default; do not enable it for private data.
"""

def main() -> None:
    # STEP 5 — FLEXIBLE MEDICAL AI GRADIO APP (single self-contained Colab cell)
    # Supports:
    # A) Complete UCSF longitudinal NIfTI ZIP (both timepoints + segmentation masks)
    # B) FLAIR-only longitudinal UCSF ZIP (two FLAIR scans, no segmentation metrics)
    # C) One 3D NIfTI volume (single-scan reconstruction)
    # D) MRI slice stack: ZIP of PNG/JPG/TIFF/BMP slices OR multiple individual slice images
    #
    # Upload -> automatic detection -> validation -> reconstruction/analysis -> PDF + ZIP downloads.
    
    import os, sys, re, json, zipfile, shutil, tempfile, subprocess, importlib.util, math
    from pathlib import Path
    from datetime import datetime
    
    PACKAGES = {
        "gradio": "gradio==6.33.0",
        "nibabel": "nibabel==5.5.0",
        "numpy": "numpy==2.5.5",
        "pandas": "pandas==3.1.2",
        "matplotlib": "matplotlib==3.11.2",
        "plotly": "plotly==7.2.0",
        "scipy": "scipy==1.18.1",
        "skimage": "scikit-image==0.26.0",
        "reportlab": "reportlab==5.1.3",
        "PIL": "Pillow==13.0.0",
    }
    _missing = [pkg for module, pkg in PACKAGES.items() if importlib.util.find_spec(module) is None]
    if _missing:
        print("Installing missing dependencies:", ", ".join(_missing))
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *_missing])
    
    import numpy as np
    import pandas as pd
    import nibabel as nib
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plotly.graph_objects as go
    import gradio as gr
    from scipy import ndimage as ndi
    from skimage.measure import marching_cubes
    from PIL import Image
    from matplotlib.colors import ListedColormap, BoundaryNorm
    from matplotlib.patches import Patch
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as PDFImage, PageBreak
    from xml.sax.saxutils import escape
    
    LABELS = {
        1: "Tumor necrosis",
        2: "Edema",
        3: "Enhancing tumor",
        4: "Resection cavity",
    }
    CHANGE_NAMES = {
        1: "Persistent same label",
        2: "New abnormality",
        3: "Resolved abnormality",
        4: "Label transition",
    }
    CHANGE_COLORS = {
        1: "#AAB3BB",
        2: "#FF3030",
        3: "#2589D8",
        4: "#F2C500",
    }
    MODALITIES = ["FLAIR", "T1", "T1ce", "T2"]
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
    OUTPUT_ROOT = Path(os.environ.get("MEDICAL_AI_OUTPUT_DIR") or (Path.cwd() / "Medical_AI_Flexible_Results")).expanduser().resolve()
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    
    # Public Gradio sharing is disabled by default. Enable only for approved, de-identified or synthetic demo data.
    ENABLE_PUBLIC_GRADIO_SHARE = False
    
    def natural_key(value):
        return [int(part) if part.isdigit() else part.lower()
                for part in re.split(r"(\d+)", str(value))]
    
    def detect_patient_id(names):
        pattern = re.compile(r"^(.+)_time1_flair\.nii\.gz$", re.IGNORECASE)
        ids = sorted({m.group(1) for name in names if (m := pattern.match(name))})
        if len(ids) > 1:
            raise ValueError("More than one patient ID found in this archive. Upload one patient per ZIP.")
        return ids[0] if ids else None
    
    def safe_extract(zip_path, destination):
        destination = Path(destination).resolve()
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            if bad:
                raise ValueError(f"ZIP integrity check failed at {bad}")
            for info in zf.infolist():
                target = (destination / info.filename).resolve()
                if target != destination and destination not in target.parents:
                    raise ValueError(f"Unsafe ZIP path detected: {info.filename}")
            zf.extractall(destination)
    
    def collect_nifti(root):
        found = {}
        for path in Path(root).rglob("*"):
            if path.is_file() and path.name.lower().endswith((".nii", ".nii.gz")):
                if path.name in found:
                    raise ValueError(f"Duplicate NIfTI filename: {path.name}")
                found[path.name] = path
        return found
    
    def collect_images(root):
        return sorted(
            [p for p in Path(root).rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS],
            key=lambda p: natural_key(str(p.relative_to(root)))
        )
    
    def load_nifti(path, label):
        img = nib.load(str(path))
        arr = np.asanyarray(img.dataobj)
        if arr.ndim != 3:
            raise ValueError(f"{label}: expected a 3D volume, found shape {arr.shape}.")
        if not np.isfinite(arr).all():
            raise ValueError(f"{label}: contains NaN or infinite values.")
        return img, arr
    
    def validate_against(reference, image, array, label):
        if tuple(array.shape) != tuple(reference.shape):
            raise ValueError(f"{label}: shape mismatch {array.shape} vs {reference.shape}.")
        if not np.allclose(image.affine, reference.affine, atol=1e-3):
            raise ValueError(f"{label}: affine mismatch. Register scans/masks before spatial comparison.")
    
    def voxel_centroid(mask, affine):
        voxels = np.argwhere(mask)
        if not len(voxels):
            return None
        return nib.affines.apply_affine(affine, voxels.mean(axis=0))
    
    def components(mask, voxel_cm3):
        labels, count = ndi.label(mask, structure=ndi.generate_binary_structure(3, 2))
        if count == 0:
            return 0, 0, 0.0
        sizes = np.bincount(labels.ravel())[1:]
        largest = int(sizes.max()) if sizes.size else 0
        return int(count), largest, largest * voxel_cm3
    
    def surface_metrics(mask1, mask2, spacing, affine):
        gram = affine[:3, :3].T @ affine[:3, :3]
        if not np.allclose(gram, np.diag(np.diag(gram)), atol=1e-5, rtol=1e-5):
            return np.nan, np.nan
        if not mask1.any() or not mask2.any():
            return np.nan, np.nan
        structure = ndi.generate_binary_structure(3, 1)
        s1 = mask1 & ~ndi.binary_erosion(mask1, structure=structure, border_value=0)
        s2 = mask2 & ~ndi.binary_erosion(mask2, structure=structure, border_value=0)
        d1 = ndi.distance_transform_edt(~s2, sampling=spacing)[s1]
        d2 = ndi.distance_transform_edt(~s1, sampling=spacing)[s2]
        ds = np.concatenate([d1, d2])
        return float(ds.mean()), float(np.percentile(ds, 95))
    
    def window(volume):
        values = volume[np.isfinite(volume) & (volume > 0)]
        if not values.size:
            values = volume[np.isfinite(volume)]
        if not values.size:
            return np.zeros_like(volume, dtype=np.float32)
        lo, hi = np.percentile(values, [1, 99])
        if hi <= lo:
            hi = lo + 1.0
        return np.clip((volume - lo) / (hi - lo), 0, 1).astype(np.float32)
    
    def make_mesh(fig, mask, name, color, opacity, affine, max_axis=100, sigma=0.6):
        count = int(mask.sum())
        if count < 4:
            return False
        step = max(1, int(np.ceil(max(mask.shape) / max_axis)))
        if count < 2500:
            step = 1
        coarse = mask[::step, ::step, ::step].astype(np.float32)
        coarse = ndi.gaussian_filter(coarse, sigma=sigma)
        if coarse.min() >= 0.5 or coarse.max() <= 0.5:
            return False
        vertices, faces, _, _ = marching_cubes(coarse, level=0.5)
        vertices *= step
        world = nib.affines.apply_affine(affine, vertices)
        fig.add_trace(go.Mesh3d(
            x=world[:, 0], y=world[:, 1], z=world[:, 2],
            i=faces[:, 0], j=faces[:, 1], k=faces[:, 2],
            color=color, opacity=opacity, name=name,
            hovertemplate=name + "<extra></extra>",
            flatshading=False,
            lighting=dict(ambient=0.62, diffuse=0.72, specular=0.12, roughness=0.85)
        ))
        return True
    
    def foreground_mask(volume):
        arr = np.asarray(volume, dtype=np.float32)
        values = arr[np.isfinite(arr) & (arr > 0)]
        if values.size < 32:
            values = arr[np.isfinite(arr)]
        if values.size < 32 or float(values.max()) <= float(values.min()):
            raise ValueError("Not enough intensity variation to generate a 3D surface.")
        threshold = float(np.percentile(values, 22))
        mask = np.isfinite(arr) & (arr > threshold)
        mask = ndi.binary_closing(mask, iterations=2)
        labels, count = ndi.label(mask, structure=ndi.generate_binary_structure(3, 2))
        if count:
            sizes = np.bincount(labels.ravel())
            sizes[0] = 0
            mask = labels == int(np.argmax(sizes))
        mask = ndi.binary_fill_holes(mask)
        return mask
    
    def make_single_scan_3d(volume, affine, label):
        fig = go.Figure()
        mask = foreground_mask(volume)
        added = make_mesh(fig, mask, "MRI intensity-derived foreground surface",
                          "#B9C5CF", 0.72, affine, max_axis=105, sigma=1.0)
        if not added:
            fig.add_annotation(text="Could not extract a stable 3D foreground surface.", showarrow=False)
        fig.update_layout(
            title=f"{label} — 3D intensity-derived surface (not tumor segmentation)",
            scene=dict(xaxis_title="X / R", yaxis_title="Y / A", zaxis_title="Z / S",
                       aspectmode="data", bgcolor="white"),
            paper_bgcolor="white", height=620, margin=dict(l=0, r=0, t=55, b=0)
        )
        return fig
    
    def make_two_scan_3d(volume1, volume2, affine, patient_id):
        fig = go.Figure()
        mask1, mask2 = foreground_mask(volume1), foreground_mask(volume2)
        make_mesh(fig, mask1, "Timepoint 1 MRI foreground", "#4C9BD6", 0.35, affine, max_axis=92, sigma=1.0)
        make_mesh(fig, mask2, "Timepoint 2 MRI foreground", "#F08A62", 0.35, affine, max_axis=92, sigma=1.0)
        fig.update_layout(
            title=f"{patient_id} — FLAIR foreground comparison (not segmentation)",
            scene=dict(xaxis_title="R / X", yaxis_title="A / Y", zaxis_title="S / Z",
                       aspectmode="data", bgcolor="white"),
            paper_bgcolor="white", height=620, margin=dict(l=0, r=0, t=55, b=0)
        )
        return fig
    
    def make_full_temporal_3d(volume, seg1, seg2, affine, patient_id):
        ab1, ab2 = seg1 > 0, seg2 > 0
        classes = {
            1: ab1 & ab2 & (seg1 == seg2),
            2: (~ab1) & ab2,
            3: ab1 & (~ab2),
            4: ab1 & ab2 & (seg1 != seg2),
        }
        fig = go.Figure()
        shell = foreground_mask(volume)
        make_mesh(fig, shell, "Approximate MRI foreground envelope", "#C5CDD4",
                  0.13, affine, max_axis=88, sigma=1.15)
        for code, name in CHANGE_NAMES.items():
            make_mesh(fig, classes[code], name, CHANGE_COLORS[code],
                      0.34 if code == 1 else 0.92, affine, max_axis=105)
        # Centroids of provided enhancing-tumor label at both timepoints.
        for tp, seg in (("Timepoint 1", seg1), ("Timepoint 2", seg2)):
            coords = np.argwhere(seg == 3)
            if len(coords):
                center = nib.affines.apply_affine(affine, coords.mean(axis=0))
                fig.add_trace(go.Scatter3d(
                    x=[center[0]], y=[center[1]], z=[center[2]], mode="markers",
                    marker=dict(size=6, color="#FF1010", line=dict(color="white", width=2)),
                    name=f"{tp} enhancing-tumor centroid"
                ))
        fig.update_layout(
            title=f"{patient_id} — 3D longitudinal segmentation change",
            scene=dict(xaxis_title="R (mm)", yaxis_title="A (mm)", zaxis_title="S (mm)",
                       aspectmode="data", bgcolor="white"),
            paper_bgcolor="white", height=680, margin=dict(l=0, r=0, t=55, b=0)
        )
        return fig, classes
    
    def save_rgb_preview(figure, destination):
        """Save a Matplotlib figure as a portable RGB PNG for Gradio and PDF use."""
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temp_path = destination.with_name(destination.stem + "_rgba.png")
        figure.savefig(temp_path, format="png", dpi=170, bbox_inches="tight",
                       facecolor="white", transparent=False)
        with Image.open(temp_path) as image:
            image.convert("RGB").save(destination, format="PNG", optimize=True)
        temp_path.unlink(missing_ok=True)
        return str(destination.resolve())
    
    def make_orthogonal_figure(volume, title, overlay=None):
        disp = window(volume)
        fig, axes = plt.subplots(1, 3, figsize=(14, 4.8))
        z, y, x = [n // 2 for n in volume.shape]
        planes = [
            ("Axial", np.rot90(disp[:, :, z]), np.rot90(overlay[:, :, z]) if overlay is not None else None),
            ("Coronal", np.rot90(disp[:, y, :]), np.rot90(overlay[:, y, :]) if overlay is not None else None),
            ("Sagittal", np.rot90(disp[x, :, :]), np.rot90(overlay[x, :, :]) if overlay is not None else None),
        ]
        for ax, (name, image, mask) in zip(axes, planes):
            ax.imshow(image, cmap="gray", origin="lower")
            if mask is not None:
                cmap = ListedColormap([CHANGE_COLORS[1], CHANGE_COLORS[2], CHANGE_COLORS[3], CHANGE_COLORS[4]])
                norm = BoundaryNorm([0.5, 1.5, 2.5, 3.5, 4.5], cmap.N)
                masked = np.ma.masked_where(mask == 0, mask)
                ax.imshow(masked, cmap=cmap, norm=norm, alpha=0.72, origin="lower")
            ax.set_title(name)
            ax.axis("off")
        fig.suptitle(title)
        fig.tight_layout()
        return fig
    
    def create_pdf_report(pdf_path, title, summary_lines, validation_lines, metric_df=None, image_path=None):
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name="ReportTitleFlex", parent=styles["Title"], fontName="Helvetica-Bold",
            fontSize=19, leading=23, alignment=1, textColor=colors.HexColor("#17324D"),
            spaceAfter=8
        ))
        styles.add(ParagraphStyle(name="SmallFlex", parent=styles["BodyText"], fontSize=8.5, leading=12, spaceAfter=5))
        story = [
            Paragraph(escape(title), styles["ReportTitleFlex"]),
            Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", styles["Normal"]),
            Spacer(1, 8),
            Paragraph("1. Processing summary", styles["Heading2"]),
        ]
        for line in summary_lines:
            story.append(Paragraph("• " + escape(str(line)), styles["SmallFlex"]))
        story.append(Paragraph("2. Input validation", styles["Heading2"]))
        for line in validation_lines:
            story.append(Paragraph("• " + escape(str(line)), styles["SmallFlex"]))
        if metric_df is not None and not metric_df.empty:
            story.append(Paragraph("3. Quantitative measurements", styles["Heading2"]))
            preferred = [
                "Region", "T1 volume (cm³)", "T2 volume (cm³)",
                "Difference (cm³)", "Change (%)", "Dice", "Jaccard",
                "Centroid displacement (mm)"
            ]
            report_df = metric_df[[c for c in preferred if c in metric_df.columns]]
            headers = list(report_df.columns)
            rows = [headers]
            for _, row in report_df.iterrows():
                vals = []
                for value in row.tolist():
                    if pd.isna(value):
                        vals.append("N/A")
                    elif isinstance(value, (float, np.floating)):
                        vals.append(f"{float(value):.3f}")
                    else:
                        vals.append(str(value))
                rows.append(vals)
            widths = [170*mm / len(headers)] * len(headers)
            table = Table(rows, colWidths=widths, repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#174A6E")),
                ("TEXTCOLOR", (0,0), (-1,0), colors.white),
                ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
                ("FONTSIZE", (0,0), (-1,-1), 6.7),
                ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#CBD5DF")),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F6F9")]),
                ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ]))
            story.append(table)
        if image_path and Path(image_path).is_file():
            story.append(Paragraph("4. MRI visualization", styles["Heading2"]))
            story.append(PDFImage(str(image_path), width=175*mm, height=73*mm))
        story.append(Spacer(1, 8))
        story.append(Paragraph("Methodology and limitations", styles["Heading2"]))
        story.append(Paragraph(
            "The output depends on the uploaded MRI files and supplied segmentation masks, if any. "
            "A 2D slice stack without segmentation is reconstructed as an intensity volume only; "
            "it does not produce tumor labels, tumor volumes, Dice/Jaccard, or clinical response claims. "
            "For ordinary image slices, physical scale is reliable only when the user supplies correct "
            "pixel and slice spacing. Unknown spacing is retained as voxel units.",
            styles["SmallFlex"]
        ))
        doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, rightMargin=15*mm, leftMargin=15*mm,
                                topMargin=14*mm, bottomMargin=15*mm, title=title)
        doc.build(story)
    
    def process_upload(uploaded_files, modality, pixel_spacing, slice_spacing):
        if not uploaded_files:
            raise gr.Error("Upload a UCSF ZIP, one NIfTI volume, or a stack of MRI slice images.")
        paths = [Path(p) for p in uploaded_files]
        if any(not p.exists() for p in paths):
            raise gr.Error("One or more uploaded files are no longer available. Please upload again.")
        work = Path(tempfile.mkdtemp(prefix="medical_ai_flexible_"))
        try:
            input_mode = None
            validation = []
            metrics_df = pd.DataFrame()
            centroids_df = pd.DataFrame()
            change_df = pd.DataFrame()
            transition_df = pd.DataFrame()
            temporal_fig = None
            orth_fig = None
            mri_preview_path = None
            report_title = "Medical AI MRI Analysis"
            summary_lines = []
            output_files = []
    
            is_zip = len(paths) == 1 and paths[0].suffix.lower() == ".zip"
            if is_zip:
                extracted = work / "extracted"
                extracted.mkdir()
                safe_extract(paths[0], extracted)
                nifti_map = collect_nifti(extracted)
                image_paths = collect_images(extracted)
                patient_id = detect_patient_id(nifti_map.keys())
    
                if patient_id:
                    # UCSF longitudinal NIfTI profile: FLAIR pair mandatory.
                    flair_names = [
                        f"{patient_id}_time1_flair.nii.gz",
                        f"{patient_id}_time2_flair.nii.gz",
                    ]
                    missing_flair = [n for n in flair_names if n not in nifti_map]
                    if missing_flair:
                        raise ValueError("UCSF patient ID was detected, but required FLAIR files are missing: " + str(missing_flair))
    
                    all_modalities = ["flair", "t1", "t1ce", "t2"]
                    available_modalities = [
                        m.upper() if m != "t1ce" else "T1ce"
                        for m in all_modalities
                        if f"{patient_id}_time1_{m}.nii.gz" in nifti_map
                        and f"{patient_id}_time2_{m}.nii.gz" in nifti_map
                    ]
                    actual_modality = modality
                    suffix = {"FLAIR": "flair", "T1": "t1", "T1ce": "t1ce", "T2": "t2"}[actual_modality]
                    selected_names = [
                        f"{patient_id}_time1_{suffix}.nii.gz",
                        f"{patient_id}_time2_{suffix}.nii.gz",
                    ]
                    modality_warning = None
                    if not all(n in nifti_map for n in selected_names):
                        actual_modality = "FLAIR"
                        selected_names = flair_names
                        modality_warning = (
                            f"Selected {modality} is not present at both timepoints; "
                            "automatically used FLAIR instead."
                        )
    
                    loaded = {}
                    reference_img = None
                    segmentation_names = [
                        f"{patient_id}_time1_seg.nii.gz",
                        f"{patient_id}_time2_seg.nii.gz",
                    ]
                    # Validate required selected MRI pair first; optional files must not become
                    # the geometry reference merely because they appear first in ZIP order.
                    core_names = list(selected_names) + [n for n in segmentation_names if n in nifti_map]
                    for name in core_names:
                        img, arr = load_nifti(nifti_map[name], name)
                        if reference_img is None:
                            reference_img = img
                        else:
                            validate_against(reference_img, img, arr, name)
                        if name.endswith("_seg.nii.gz"):
                            if not np.allclose(arr, np.rint(arr), atol=1e-5):
                                raise ValueError(f"{name}: segmentation labels must be integers.")
                            unexpected = set(np.rint(arr).astype(np.int16).ravel().tolist()) - {0,1,2,3,4}
                            if unexpected:
                                raise ValueError(f"{name}: unsupported labels {sorted(unexpected)}.")
                        loaded[name] = (img, arr)
    
                    # Check any additional modality pairs present in the archive without requiring them.
                    checked_names = set(core_names)
                    for extra_modality in all_modalities:
                        extra_pair = [
                            f"{patient_id}_time1_{extra_modality}.nii.gz",
                            f"{patient_id}_time2_{extra_modality}.nii.gz",
                        ]
                        if all(n in nifti_map for n in extra_pair) and not any(n in checked_names for n in extra_pair):
                            for extra_name in extra_pair:
                                extra_img, extra_arr = load_nifti(nifti_map[extra_name], extra_name)
                                validate_against(reference_img, extra_img, extra_arr, extra_name)
                                validation.append(f"PASS optional modality pair: {extra_name}")
                                checked_names.add(extra_name)
    
                    if (f"{patient_id}_time1_seg.nii.gz" in nifti_map) != (f"{patient_id}_time2_seg.nii.gz" in nifti_map):
                        validation.append(
                            "WARNING: only one segmentation mask was supplied; segmentation-based temporal metrics skipped."
                        )
    
                    # Optional subtraction is used only when it aligns with the selected FLAIR pair.
                    subtraction_name = f"{patient_id}_flair_subtraction.nii.gz"
                    if subtraction_name in nifti_map:
                        try:
                            sub_img, sub_arr = load_nifti(nifti_map[subtraction_name], subtraction_name)
                            validate_against(reference_img, sub_img, sub_arr, subtraction_name)
                            loaded[subtraction_name] = (sub_img, sub_arr)
                        except Exception as optional_error:
                            validation.append(
                                f"WARNING optional subtraction ignored: {subtraction_name} "
                                f"({type(optional_error).__name__}: {optional_error})"
                            )
    
                    img1, vol1 = loaded[selected_names[0]]
                    img2, vol2 = loaded[selected_names[1]]
                    affine = img1.affine
                    spacing = nib.affines.voxel_sizes(affine)[:3]
                    voxel_mm3 = float(np.prod(spacing))
                    voxel_cm3 = voxel_mm3 / 1000.0
                    seg1_name = f"{patient_id}_time1_seg.nii.gz"
                    seg2_name = f"{patient_id}_time2_seg.nii.gz"
                    has_seg = seg1_name in nifti_map and seg2_name in nifti_map
                    profile = "Segmentation-enabled UCSF longitudinal analysis" if has_seg else "FLAIR-only longitudinal analysis (no segmentation masks)"
                    input_mode = profile
                    report_title = f"{patient_id} — {profile}"
                    validation.extend([
                        f"Patient ID: {patient_id}",
                        f"Profile detected: {profile}",
                        f"Selected MRI modality: {actual_modality}",
                        f"Available modality pairs: {', '.join(available_modalities) or 'FLAIR only'}",
                        f"Volume shape: {vol1.shape}",
                        f"Voxel spacing (mm): {tuple(round(float(v), 4) for v in spacing)}",
                        f"Required FLAIR files: PASS",
                        f"Segmentation masks: {'both present' if has_seg else 'not both present; segmentation analysis skipped'}",
                    ])
                    validation.extend([f"PASS {name}" for name in selected_names])
                    if modality_warning:
                        validation.append("NOTICE: " + modality_warning)
    
                    # Common MRI orthogonal slices, with full temporal label overlay where masks exist.
                    overlay = None
                    if has_seg:
                        seg1 = np.rint(loaded[seg1_name][1]).astype(np.uint8)
                        seg2 = np.rint(loaded[seg2_name][1]).astype(np.uint8)
                        ab1, ab2 = seg1 > 0, seg2 > 0
                        classes = {
                            1: ab1 & ab2 & (seg1 == seg2),
                            2: (~ab1) & ab2,
                            3: ab1 & (~ab2),
                            4: ab1 & ab2 & (seg1 != seg2),
                        }
                        overlay = np.zeros(seg1.shape, dtype=np.uint8)
                        for code, mask in classes.items():
                            overlay[mask] = code
    
                        # Label-wise metrics and centroid coordinates.
                        label_rows = []
                        centroid_rows = []
                        for label, region in LABELS.items():
                            mask1, mask2 = seg1 == label, seg2 == label
                            n1, n2 = int(mask1.sum()), int(mask2.sum())
                            inter = int(np.count_nonzero(mask1 & mask2))
                            union = n1 + n2 - inter
                            dice = 2 * inter / (n1+n2) if n1+n2 else np.nan
                            jac = inter / union if union else np.nan
                            v1, v2 = n1 * voxel_cm3, n2 * voxel_cm3
                            c1, c2 = voxel_centroid(mask1, affine), voxel_centroid(mask2, affine)
                            displacement = float(np.linalg.norm(c2-c1)) if c1 is not None and c2 is not None else np.nan
                            comp1, largest1, largest_vol1 = components(mask1, voxel_cm3)
                            comp2, largest2, largest_vol2 = components(mask2, voxel_cm3)
                            assd, hd95 = surface_metrics(mask1, mask2, spacing, affine)
                            label_rows.append({
                                "Label": label, "Region": region,
                                "T1 volume (cm³)": round(v1, 4), "T2 volume (cm³)": round(v2, 4),
                                "Difference (cm³)": round(v2-v1, 4),
                                "Change (%)": round((v2-v1)/v1*100, 2) if v1 else np.nan,
                                "Dice": round(dice, 5) if np.isfinite(dice) else np.nan,
                                "Jaccard": round(jac, 5) if np.isfinite(jac) else np.nan,
                                "Centroid displacement (mm)": round(displacement, 3) if np.isfinite(displacement) else np.nan,
                                "T1 components": comp1, "T2 components": comp2,
                                "T1 largest component (cm³)": round(largest_vol1, 4),
                                "T2 largest component (cm³)": round(largest_vol2, 4),
                                "Surface ASSD (mm)": round(assd, 3) if np.isfinite(assd) else np.nan,
                                "Surface HD95 (mm)": round(hd95, 3) if np.isfinite(hd95) else np.nan,
                            })
                            for tp, center in (("Timepoint 1", c1), ("Timepoint 2", c2)):
                                centroid_rows.append({
                                    "Region": region, "Timepoint": tp,
                                    "R (mm)": round(float(center[0]), 3) if center is not None else np.nan,
                                    "A (mm)": round(float(center[1]), 3) if center is not None else np.nan,
                                    "S (mm)": round(float(center[2]), 3) if center is not None else np.nan,
                                })
                        metrics_df = pd.DataFrame(label_rows)
                        centroids_df = pd.DataFrame(centroid_rows)
                        abnormal1, abnormal2 = seg1 > 0, seg2 > 0
                        total1 = int(abnormal1.sum()) * voxel_cm3
                        total2 = int(abnormal2.sum()) * voxel_cm3
                        intersection = int(np.count_nonzero(abnormal1 & abnormal2))
                        union = int(abnormal1.sum() + abnormal2.sum() - intersection)
                        overall_dice = 2*intersection/(abnormal1.sum()+abnormal2.sum()) if (abnormal1.sum()+abnormal2.sum()) else np.nan
                        overall_jac = intersection/union if union else np.nan
                        change_rows = []
                        change_counts = {}
                        for code, name in CHANGE_NAMES.items():
                            count = int((overlay == code).sum())
                            change_counts[name] = count
                            change_rows.append({
                                "Change class": name, "Voxels": count,
                                "Volume (cm³)": round(count*voxel_cm3, 4)
                            })
                        change_df = pd.DataFrame(change_rows)
                        transition_counts = np.bincount(
                            (seg1.astype(np.int64)*5 + seg2.astype(np.int64)).ravel(),
                            minlength=25
                        ).reshape(5,5)
                        transition_df = pd.DataFrame(transition_counts)
                        temporal_fig, classes = make_full_temporal_3d(vol2, seg1, seg2, affine, patient_id)
                        summary_lines.extend([
                            f"Full segmentation analysis completed for {patient_id}.",
                            f"Abnormality-mask volume: {total1:.3f} → {total2:.3f} cm³ ({total2-total1:+.3f} cm³).",
                            f"Overall mask Dice: {overall_dice:.4f}; Jaccard: {overall_jac:.4f}.",
                            "Region-specific volumes, overlap, centroids, components and surface metrics were calculated.",
                        ])
                    else:
                        # FLAIR-only: prefer the supplied subtraction volume if present.
                        temporal_fig = make_two_scan_3d(vol1, vol2, affine, patient_id)
                        subtraction_name = f"{patient_id}_flair_subtraction.nii.gz"
                        if subtraction_name in loaded:
                            subtraction_volume = np.asarray(loaded[subtraction_name][1], dtype=np.float32)
                            diff_source_label = "Provided FLAIR subtraction (absolute intensity)"
                            validation.append("PASS optional subtraction volume used for display: " + subtraction_name)
                        else:
                            subtraction_volume = np.abs(window(vol2) - window(vol1))
                            diff_source_label = "Derived absolute normalized FLAIR intensity difference"
                        diff = window(np.abs(subtraction_volume))
                        z = int(np.argmax(diff.mean(axis=(0,1))))
                        fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
                        axes[0].imshow(np.rot90(window(vol1[:,:,z])), cmap="gray", origin="lower")
                        axes[0].set_title("Timepoint 1 FLAIR")
                        axes[1].imshow(np.rot90(window(vol2[:,:,z])), cmap="gray", origin="lower")
                        axes[1].set_title("Timepoint 2 FLAIR")
                        axes[2].imshow(np.rot90(diff[:,:,z]), cmap="magma", origin="lower")
                        axes[2].set_title(diff_source_label)
                        for ax in axes: ax.axis("off")
                        fig.suptitle(f"{patient_id} — FLAIR-only comparison (not tumor segmentation)")
                        fig.tight_layout()
                        orth_fig = fig
                        summary_lines.extend([
                            "FLAIR-only longitudinal profile completed.",
                            "No segmentation masks were supplied for both timepoints.",
                            "Segmentation-based tumor volumes, Dice, Jaccard, centroids and temporal label maps were skipped.",
                            "Intensity difference is a descriptive image comparison, not tumor detection or progression assessment.",
                        ])
    
                    if orth_fig is None:
                        orth_fig = make_orthogonal_figure(vol2, f"{patient_id} — {actual_modality}", overlay=overlay)
    
                    # Store selected scans.
                    patient_out = OUTPUT_ROOT / patient_id
                    if patient_out.exists(): shutil.rmtree(patient_out)
                    patient_out.mkdir(parents=True, exist_ok=True)
                    fig_png = patient_out / f"{patient_id}_{actual_modality}_views.png"
                    mri_preview_path = save_rgb_preview(orth_fig, fig_png)
                    plt.close(orth_fig)
                    html3d = patient_out / f"{patient_id}_3D_visualization.html"
                    temporal_fig.write_html(str(html3d), include_plotlyjs="cdn")
                    for name, vol, img in (
                        (f"{patient_id}_time1_{actual_modality}_reconstructed.nii.gz", vol1, img1),
                        (f"{patient_id}_time2_{actual_modality}_reconstructed.nii.gz", vol2, img2),
                    ):
                        out_img = nib.Nifti1Image(vol.astype(np.float32), img.affine, img.header)
                        out_path = patient_out / name
                        nib.save(out_img, str(out_path))
                        output_files.append(out_path)
    
                    if has_seg:
                        header = reference_img.header.copy()
                        header.set_data_dtype(np.uint8)
                        change_path = patient_out / f"{patient_id}_temporal_change_map.nii.gz"
                        nib.save(nib.Nifti1Image(overlay.astype(np.uint8), affine, header), str(change_path))
                        metrics_df.to_csv(patient_out / "region_metrics.csv", index=False)
                        centroids_df.to_csv(patient_out / "centroids.csv", index=False)
                        change_df.to_csv(patient_out / "temporal_change_classes.csv", index=False)
                        transition_df.to_csv(patient_out / "label_transition_matrix.csv")
    
                elif nifti_map:
                    # Single 3D NIfTI volume, not a longitudinal UCSF package.
                    if len(nifti_map) != 1:
                        raise ValueError(
                            "This NIfTI archive is not a recognized UCSF longitudinal package. "
                            "For a single scan, upload one .nii/.nii.gz file or a ZIP containing exactly one volume."
                        )
                    name, path = next(iter(nifti_map.items()))
                    image, volume = load_nifti(path, name)
                    affine = image.affine
                    spacing = nib.affines.voxel_sizes(affine)[:3]
                    patient_id = Path(name).name.replace(".nii.gz","").replace(".nii","")
                    input_mode = "Single 3D NIfTI reconstruction"
                    report_title = f"{patient_id} — Single MRI volume"
                    orth_fig = make_orthogonal_figure(volume, f"{patient_id} — MRI orthogonal views")
                    temporal_fig = make_single_scan_3d(volume, affine, patient_id)
                    validation.extend([
                        f"Profile detected: {input_mode}",
                        f"File: {name}",
                        f"Shape: {volume.shape}",
                        f"Voxel spacing (mm): {tuple(float(x) for x in spacing)}",
                        "No temporal comparison or segmentation metrics available for a single scan.",
                    ])
                    summary_lines.extend([
                        "Single 3D MRI volume reconstructed and visualized.",
                        "No second timepoint or segmentation mask was supplied.",
                    ])
                    patient_out = OUTPUT_ROOT / patient_id
                    if patient_out.exists(): shutil.rmtree(patient_out)
                    patient_out.mkdir(parents=True, exist_ok=True)
                    fig_png = patient_out / "orthogonal_views.png"
                    mri_preview_path = save_rgb_preview(orth_fig, fig_png)
                    plt.close(orth_fig)
                    temporal_fig.write_html(str(patient_out / "3D_visualization.html"), include_plotlyjs="cdn")
                    out_nifti = patient_out / f"{patient_id}_reconstructed.nii.gz"
                    nib.save(nib.Nifti1Image(volume.astype(np.float32), affine, image.header), str(out_nifti))
                elif image_paths:
                    # ZIP of ordinary 2D slices, ordered naturally by relative path.
                    stack_files = image_paths
                    # A single ZIP should contain one series/timepoint only. Distinct
                    # immediate parent folders are ambiguous and must not be concatenated.
                    parent_groups = {str(p.parent.relative_to(extracted)) for p in stack_files}
                    if len(parent_groups) > 1:
                        raise ValueError(
                            "The ZIP contains image slices in multiple folders/series: "
                            + ", ".join(sorted(parent_groups))
                            + ". Upload one timepoint/series per ZIP, or select one series only."
                        )
                    patient_id = Path(paths[0].name).stem if paths[0].suffix.lower() == ".zip" else "MRI_Slice_Stack"
                    volume, dims = [], None
                    for path in stack_files:
                        with Image.open(path) as im:
                            frame = np.asarray(im.convert("L"), dtype=np.float32)
                        if dims is None: dims = frame.shape
                        elif frame.shape != dims:
                            raise ValueError(
                                f"Slice dimensions are inconsistent. {path.name} has {frame.shape}, expected {dims}. "
                                "Do not resize slices automatically; verify the source export."
                            )
                        volume.append(frame)
                    if len(volume) < 2:
                        raise ValueError("A 3D reconstruction needs at least 2 ordered slice images.")
                    volume = np.stack(volume, axis=2)
                    has_physical_spacing = pixel_spacing is not None and slice_spacing is not None
                    px = float(pixel_spacing) if pixel_spacing is not None else 1.0
                    sz = float(slice_spacing) if slice_spacing is not None else 1.0
                    if px <= 0 or sz <= 0:
                        raise ValueError("Pixel spacing and slice spacing must be positive values.")
                    affine = np.diag([px, px, sz, 1.0])
                    input_mode = "2D MRI slice-stack reconstruction"
                    report_title = f"{patient_id} — 2D slice-stack reconstruction"
                    orth_fig = make_orthogonal_figure(volume, f"{patient_id} — reconstructed MRI slice stack")
                    temporal_fig = make_single_scan_3d(volume, affine, patient_id)
                    validation.extend([
                        f"Profile detected: {input_mode}",
                        f"Slice count: {len(stack_files)}",
                        f"Reconstructed array shape (row, column, slice): {volume.shape}",
                        f"Slice dimensions: {dims}",
                        f"Natural filename ordering: applied",
                        f"Pixel spacing supplied: {has_physical_spacing}",
                        f"In-plane pixel spacing: {px} {'mm' if pixel_spacing is not None else 'voxel unit (assumed)'}",
                        f"Slice spacing: {sz} {'mm' if slice_spacing is not None else 'voxel unit (assumed)'}",
                        "No segmentation mask supplied; tumor-specific metrics are not available.",
                    ])
                    if not has_physical_spacing:
                        validation.append(
                            "WARNING: spacing was not fully provided. NIfTI affine uses unit voxel spacing; "
                            "physical lengths/volumes must not be interpreted as mm/cm³."
                        )
                        summary_lines.append(
                            "Physical scale unavailable: spacing metadata was not fully supplied. "
                            "Coordinates are voxel-based, not reliable millimetres."
                        )
                    summary_lines.extend([
                        f"Reconstructed a 3D volume from {len(stack_files)} 2D images.",
                        "Generated orthogonal slices and an intensity-derived 3D surface.",
                        "No temporal metrics or tumor segmentation were generated from the image stack alone.",
                    ])
                    patient_out = OUTPUT_ROOT / patient_id
                    if patient_out.exists(): shutil.rmtree(patient_out)
                    patient_out.mkdir(parents=True, exist_ok=True)
                    fig_png = patient_out / "slice_stack_orthogonal_views.png"
                    orth_fig.savefig(fig_png, dpi=170, bbox_inches="tight")
                    plt.close(orth_fig)
                    temporal_fig.write_html(str(patient_out / "3D_visualization.html"), include_plotlyjs="cdn")
                    header = nib.Nifti1Header()
                    header.set_data_dtype(np.float32)
                    header.set_xyzt_units("mm" if has_physical_spacing else "unknown")
                    out_nifti = patient_out / f"{patient_id}_reconstructed_from_slices.nii.gz"
                    nib.save(nib.Nifti1Image(volume.astype(np.float32), affine, header), str(out_nifti))
                else:
                    raise ValueError(
                        "ZIP contains neither UCSF NIfTI volumes nor supported 2D slice images "
                        "(.png, .jpg, .jpeg, .tif, .tiff, .bmp)."
                    )
    
            else:
                # Multi-file images or a direct single NIfTI input.
                if len(paths) == 1 and paths[0].name.lower().endswith((".nii", ".nii.gz")):
                    image, volume = load_nifti(paths[0], paths[0].name)
                    patient_id = paths[0].name.replace(".nii.gz","").replace(".nii","")
                    input_mode = "Single 3D NIfTI reconstruction"
                    report_title = f"{patient_id} — Single MRI volume"
                    affine = image.affine
                    orth_fig = make_orthogonal_figure(volume, f"{patient_id} — MRI orthogonal views")
                    temporal_fig = make_single_scan_3d(volume, affine, patient_id)
                    validation.extend([
                        f"Profile detected: {input_mode}",
                        f"File: {paths[0].name}",
                        f"Shape: {volume.shape}",
                        f"Voxel spacing (mm): {tuple(float(v) for v in nib.affines.voxel_sizes(affine)[:3])}",
                        "No temporal comparison or segmentation metrics available for a single scan."
                    ])
                    summary_lines.extend(["Single 3D MRI volume reconstructed.", "No segmentation or temporal comparison available."])
                    patient_out = OUTPUT_ROOT / patient_id
                    if patient_out.exists(): shutil.rmtree(patient_out)
                    patient_out.mkdir(parents=True, exist_ok=True)
                    mri_preview_path = save_rgb_preview(orth_fig, patient_out / "orthogonal_views.png")
                    plt.close(orth_fig)
                    temporal_fig.write_html(str(patient_out / "3D_visualization.html"), include_plotlyjs="cdn")
                    out_nifti = patient_out / f"{patient_id}_reconstructed.nii.gz"
                    nib.save(nib.Nifti1Image(volume.astype(np.float32), affine, image.header), str(out_nifti))
                else:
                    if any(p.suffix.lower() not in IMAGE_EXTENSIONS for p in paths):
                        raise ValueError("For multi-file upload, select only 2D image slices (PNG/JPG/TIFF/BMP).")
                    paths = sorted(paths, key=lambda p: natural_key(p.name))
                    arrays, dims = [], None
                    for path in paths:
                        with Image.open(path) as im:
                            frame = np.asarray(im.convert("L"), dtype=np.float32)
                        if dims is None: dims = frame.shape
                        elif frame.shape != dims:
                            raise ValueError(
                                f"Inconsistent dimensions: {path.name} has {frame.shape}, expected {dims}. "
                                "Automatic resizing is disabled to preserve geometry."
                            )
                        arrays.append(frame)
                    if len(arrays) < 2:
                        raise ValueError("Upload at least 2 ordered slice images for 3D reconstruction.")
                    volume = np.stack(arrays, axis=2)
                    physical = pixel_spacing is not None and slice_spacing is not None
                    px = float(pixel_spacing) if pixel_spacing is not None else 1.0
                    sz = float(slice_spacing) if slice_spacing is not None else 1.0
                    if px <= 0 or sz <= 0:
                        raise ValueError("Spacing values must be positive.")
                    affine = np.diag([px, px, sz, 1.0])
                    patient_id = "MRI_Slice_Stack"
                    input_mode = "2D MRI slice-stack reconstruction"
                    report_title = "MRI Slice Stack — 3D Reconstruction"
                    orth_fig = make_orthogonal_figure(volume, "Reconstructed MRI slice stack")
                    temporal_fig = make_single_scan_3d(volume, affine, patient_id)
                    validation.extend([
                        f"Profile detected: {input_mode}",
                        f"Slice count: {len(arrays)}",
                        f"Reconstructed shape: {volume.shape}",
                        f"Slice dimensions: {dims}",
                        "Slices naturally sorted by filename.",
                        f"Pixel spacing: {px} {'mm' if pixel_spacing is not None else '(assumed voxel unit)'}",
                        f"Slice spacing: {sz} {'mm' if slice_spacing is not None else '(assumed voxel unit)'}",
                        "No segmentation supplied; tumor-specific metrics not available.",
                    ])
                    if not physical:
                        validation.append("WARNING: physical spacing incomplete; spatial scale is in voxel units.")
                    summary_lines.extend([
                        f"Reconstructed a 3D volume from {len(arrays)} uploaded 2D slices.",
                        "Generated orthogonal MRI views and an intensity-derived 3D surface.",
                        "No tumor segmentation or temporal metrics were inferred."
                    ])
                    patient_out = OUTPUT_ROOT / patient_id
                    if patient_out.exists(): shutil.rmtree(patient_out)
                    patient_out.mkdir(parents=True, exist_ok=True)
                    mri_preview_path = save_rgb_preview(orth_fig, patient_out / "slice_stack_orthogonal_views.png")
                    plt.close(orth_fig)
                    temporal_fig.write_html(str(patient_out / "3D_visualization.html"), include_plotlyjs="cdn")
                    header = nib.Nifti1Header()
                    header.set_data_dtype(np.float32)
                    header.set_xyzt_units("mm" if physical else "unknown")
                    out_nifti = patient_out / "reconstructed_from_slices.nii.gz"
                    nib.save(nib.Nifti1Image(volume.astype(np.float32), affine, header), str(out_nifti))
    
            # -------------------- Shared report + downloadable package --------------------
            patient_out = OUTPUT_ROOT / patient_id
            patient_out.mkdir(parents=True, exist_ok=True)
            # Ensure the orthogonal-view image is saved for every input profile, including
            # full UCSF longitudinal archives, so the PDF contains a real figure.
            existing_view_files = [
                patient_out / f"{patient_id}_{actual_modality}_views.png"
                if "actual_modality" in locals() else patient_out / "__missing__",
                patient_out / "slice_stack_orthogonal_views.png",
                patient_out / "orthogonal_views.png",
            ]
            if mri_preview_path and Path(mri_preview_path).is_file():
                existing_view_files.insert(0, Path(mri_preview_path))
            valid_preview = next(
                (p for p in existing_view_files if p.is_file() and p.stat().st_size > 0),
                None
            )
            if valid_preview is None:
                common_view_path = patient_out / "orthogonal_views.png"
                mri_preview_path = save_rgb_preview(orth_fig, common_view_path)
                plt.close(orth_fig)
            else:
                mri_preview_path = str(valid_preview.resolve())
            pdf_path = patient_out / f"{patient_id}_Medical_AI_Report.pdf"
            create_pdf_report(
                pdf_path, report_title, summary_lines, validation,
                metric_df=metrics_df if not metrics_df.empty else None,
                image_path=mri_preview_path
            )
    
            # Ensure PDF, package and all outputs exist.
            if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
                raise RuntimeError("PDF report was not generated.")
            package = OUTPUT_ROOT / f"{patient_id}_Complete_Analysis_Package.zip"
            with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for item in sorted(patient_out.iterdir()):
                    if item.is_file():
                        zf.write(item, arcname=item.name)
            if not zipfile.is_zipfile(package) or package.stat().st_size == 0:
                raise RuntimeError("Output ZIP failed integrity check.")
            with zipfile.ZipFile(package) as zf:
                bad = zf.testzip()
                if bad:
                    raise RuntimeError(f"Output ZIP integrity failure at {bad}")
    
            summary_md = (
                f"## {escape(patient_id)} — Processing complete\n"
                f"**Detected profile:** {escape(input_mode)}\n\n"
                + "\n".join(f"- {escape(line)}" for line in summary_lines)
                + "\n\n**Important:** Results are based on supplied images and masks. "
                  "A plain slice stack does not provide tumor labels or clinical diagnosis."
            )
            validation_text = "\n".join(validation)
            return (
                summary_md, validation_text, mri_preview_path, temporal_fig,
                metrics_df, centroids_df, change_df, transition_df,
                str(pdf_path.resolve()), str(package.resolve())
            )
    
        except Exception as exc:
            message = f"PROCESSING FAILED\n{type(exc).__name__}: {exc}"
            return (
                f"## Processing failed\n{escape(str(exc))}",
                message,
                None, None, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), None, None
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)
    
    # -------------------- Gradio interface --------------------
    with gr.Blocks(
        title="Medical AI — Flexible MRI Reconstruction & Analysis",
        theme=gr.themes.Soft(primary_hue="blue", neutral_hue="slate")
    ) as demo:
        gr.Markdown(
            """
            # Medical AI — Flexible MRI Reconstruction & Analysis
    
            **Supported inputs**
            - Complete UCSF longitudinal ZIP with two timepoints and segmentation masks
            - FLAIR-only UCSF longitudinal ZIP
            - One 3D NIfTI volume (`.nii` / `.nii.gz`)
            - 2D MRI slice stack: ZIP of PNG/JPG/TIFF/BMP files or multiple images selected together
    
            Upload one patient ZIP, one NIfTI, or one slice stack. Uploading starts detection and processing automatically.
            """
        )
        with gr.Row():
            input_files = gr.File(
                label="Upload UCSF ZIP / NIfTI / multiple 2D MRI slices",
                file_count="multiple",
                file_types=[".zip", ".nii", ".nii.gz", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"],
                type="filepath"
            )
            modality = gr.Dropdown(
                choices=MODALITIES, value="FLAIR",
                label="MRI modality (used for UCSF NIfTI input)"
            )
        with gr.Accordion("2D slice-stack spacing (optional but recommended)", open=False):
            gr.Markdown(
                "Enter the source image pixel spacing and distance between slices when known. "
                "If left blank, the volume is reconstructed in voxel units and physical lengths/volumes are not reliable."
            )
            with gr.Row():
                pixel_spacing = gr.Number(
                    label="In-plane pixel spacing (mm)", value=None, minimum=0.0001, precision=5
                )
                slice_spacing = gr.Number(
                    label="Slice spacing / thickness (mm)", value=None, minimum=0.0001, precision=5
                )
        run_button = gr.Button("Run / Re-run analysis", variant="primary")
        summary = gr.Markdown()
        with gr.Tabs():
            with gr.Tab("Input Validation"):
                validation_out = gr.Textbox(label="Detected input profile and validation", lines=18)
            with gr.Tab("MRI Reconstruction"):
                mri_views = gr.Image(
                    label="Axial / coronal / sagittal views",
                    type="filepath",
                    format="png"
                )
            with gr.Tab("3D Visualization"):
                gr.Markdown(
                    "The 3D surface from a plain image stack is intensity-derived only. "
                    "It is not a tumor segmentation. Segmentation overlays appear only when supplied masks exist."
                )
                three_d = gr.Plot(label="Interactive 3D model")
            with gr.Tab("Temporal Metrics"):
                metrics = gr.Dataframe(label="Region-wise metrics (available only with both masks)", interactive=False, wrap=True)
                centroids = gr.Dataframe(label="Centroid coordinates (available only with both masks)", interactive=False, wrap=True)
                change_classes = gr.Dataframe(label="Temporal change classes", interactive=False, wrap=True)
                transitions = gr.Dataframe(label="Label transition matrix", interactive=False, wrap=True)
            with gr.Tab("Reports & Downloads"):
                gr.Markdown("PDF and ZIP download cards are generated after successful processing.")
                pdf_file = gr.File(label="Download PDF report", file_count="single", type="filepath")
                package_file = gr.File(label="Download complete analysis package", file_count="single", type="filepath")
    
        outputs = [summary, validation_out, mri_views, three_d, metrics, centroids,
                   change_classes, transitions, pdf_file, package_file]
        input_files.upload(
            fn=process_upload,
            inputs=[input_files, modality, pixel_spacing, slice_spacing],
            outputs=outputs
        )
        run_button.click(
            fn=process_upload,
            inputs=[input_files, modality, pixel_spacing, slice_spacing],
            outputs=outputs
        )
        modality.change(
            fn=process_upload,
            inputs=[input_files, modality, pixel_spacing, slice_spacing],
            outputs=outputs
        )
    
    print("=" * 82)
    print("SETUP COMPLETE — LAUNCHING FLEXIBLE MEDICAL AI GRADIO APP")
    print("Accepted: UCSF full ZIP, FLAIR-only ZIP, one 3D NIfTI, or 2D MRI slice stack.")
    print("=" * 82)
    demo.queue(max_size=3).launch(
        share=ENABLE_PUBLIC_GRADIO_SHARE,
        debug=False,
        allowed_paths=[str(OUTPUT_ROOT.resolve())]
    )
    


if __name__ == "__main__":
    main()
