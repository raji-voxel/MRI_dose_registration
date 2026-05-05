import SimpleITK as sitk
import numpy as np

def preprocess_image(
    input_path,
    output_path,
    mask_path=None,
    do_reorientation=True,
    do_n4=True,
):
    # --- Load image ---
    img = sitk.ReadImage(input_path)

    # --- Load and apply mask to skull strip---
    if mask_path is not None:
        mask = sitk.ReadImage(mask_path)

        # If mask is not binary, binarize it
        mask = sitk.Cast(mask > 0, sitk.sitkUInt8)

        # Apply mask
        img = sitk.Mask(img, mask)

    # --- Reorient image ---
    if do_reorientation:
        img = sitk.DICOMOrient(img, "RAS")

    # --- N4 Bias Correction ---
    if do_n4:
        n4_mask = sitk.OtsuThreshold(img, 0, 1, 200)
        img = sitk.N4BiasFieldCorrection(img, n4_mask)

    # --- Save ---
    sitk.WriteImage(img, output_path)
    return output_path

def preprocess_fuimage(
    input_path,
    output_path,
    mask_path=None,
    mask_output_path=None,
    do_reorientation=True,
    do_n4=True,
):
    # --- Load image ---
    img = sitk.ReadImage(input_path)

    # --- Load mask if provided ---
    mask = sitk.ReadImage(mask_path) if mask_path is not None else None

    # --- Reorient image (and mask if present) ---
    if do_reorientation:
        img = sitk.DICOMOrient(img, "RAS")
        if mask is not None:
            mask = sitk.DICOMOrient(mask, "RAS")

    # --- N4 Bias Correction ---
    if do_n4:
        n4_mask = mask if mask is not None else sitk.OtsuThreshold(img, 0, 1, 200)
        img = sitk.N4BiasFieldCorrection(img, n4_mask)

    # --- Save image ---
    sitk.WriteImage(img, output_path)

    # --- Save mask if provided ---
    if mask is not None and mask_output_path is not None:
        sitk.WriteImage(mask, mask_output_path)

    return output_path, mask_output_path