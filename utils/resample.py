import SimpleITK as sitk
import numpy as np

def zscore_normalize_sitk(img, mask=None):
    arr = sitk.GetArrayFromImage(img).astype(np.float32)

    if mask is None:
        raise ValueError("Mask is required")

    m = sitk.GetArrayFromImage(mask) > 0

    if m.sum() == 0:
        raise ValueError("Mask is empty or misaligned")

    vals = arr[m]

    mean = vals.mean()
    std = vals.std() + 1e-8

    arr_norm = (arr - mean) / std
    arr_norm[~m] = 0

    out = sitk.GetImageFromArray(arr_norm)
    out.CopyInformation(img)
    return out

def resample_image_and_mask(img, mask=None, new_spacing=(1.0, 1.0, 1.0)):
    original_spacing = img.GetSpacing()
    original_size = img.GetSize()

    # Compute new size for resampling
    new_size = [
        int(round(sz * spc / nspc))
        for sz, spc, nspc in zip(original_size, original_spacing, new_spacing)
    ]

    # --- Resample image (linear interpolation) ---
    resampler = sitk.ResampleImageFilter()
    resampler.SetOutputSpacing(new_spacing)
    resampler.SetSize(new_size)
    resampler.SetOutputDirection(img.GetDirection())
    resampler.SetOutputOrigin(img.GetOrigin())
    resampler.SetInterpolator(sitk.sitkLinear)
    img_resampled = resampler.Execute(img)

    # --- Resample mask (nearest neighbor) ---
    if mask is not None:
        resampler.SetInterpolator(sitk.sitkNearestNeighbor)
        mask_resampled = resampler.Execute(mask)
    else:
        mask_resampled = None

    return img_resampled, mask_resampled

def resample_zscore(
    input_path,
    output_path,
    do_resample=False,
    new_spacing=(1.0, 1.0, 1.0),
    do_zscore=False,
    mask_path=None,
    output_mask_path=None,  # NEW: specify where to save resampled mask
    ):
    # --- Load image ---
    img = sitk.ReadImage(input_path)
    
    # --- Load mask if provided ---
    mask = sitk.ReadImage(mask_path) if mask_path else None

    # --- Optional Resampling ---
    if do_resample:
        img, mask = resample_image_and_mask(img, mask, new_spacing=new_spacing)

    # --- Optional Z-score Normalization ---
    if do_zscore:
        img = zscore_normalize_sitk(img, mask)

    # --- Save resampled image ---
    sitk.WriteImage(img, output_path)

    # --- Save resampled mask ---
    if mask is not None and output_mask_path:
        sitk.WriteImage(mask, output_mask_path)

    return output_path