import os
import pydicom
import SimpleITK as sitk


def check_file(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Expected output file missing: {path}")


def check_nifti(path):
    try:
        sitk.ReadImage(path)
    except Exception:
        raise ValueError(f"NIfTI file unreadable or corrupted: {path}")


def check_mask(mask_path):
    img = sitk.ReadImage(mask_path)
    arr = sitk.GetArrayFromImage(img)
    if arr.max() == 0:
        raise ValueError("Mask is empty, skull stripping failed")


def dicom_slice_count(folder):
    count = 0
    for f in os.listdir(folder):
        try:
            ds = pydicom.dcmread(os.path.join(folder, f), stop_before_pixels=True)
            if hasattr(ds, "InstanceNumber"):
                count += 1
        except Exception:
            pass
    return count


def nifti_slice_count(nii_path):
    img = sitk.ReadImage(nii_path)
    return img.GetSize()[2]


def check_slice_count(dicom_folder, nii_path):
    dcm = dicom_slice_count(dicom_folder)
    nii = nifti_slice_count(nii_path)
    if dcm != nii:
        print(f"Warning: slice mismatch - DICOM={dcm}, NIfTI={nii}")
