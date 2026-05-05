import SimpleITK as sitk
import os

def dicom_to_nifti(dicom_folder, output_path):
    # --- 1. Read DICOM series ---
    reader = sitk.ImageSeriesReader()
    series_ids = reader.GetGDCMSeriesIDs(dicom_folder)

    if not series_ids:
        raise ValueError(f"No DICOM series found in: {dicom_folder}")

    # Use the first series found
    file_names = reader.GetGDCMSeriesFileNames(dicom_folder, series_ids[0])
    reader.SetFileNames(file_names)

    # --- 2. Load as SimpleITK image ---
    img = reader.Execute()

    # --- 3. Write as NIfTI ---
    img = sitk.Cast(img, sitk.sitkFloat32)
    sitk.WriteImage(img, output_path)

    return output_path