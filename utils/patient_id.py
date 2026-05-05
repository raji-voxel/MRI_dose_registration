import os
import pydicom

def extract_patient_id(dicom_folder):
    """Extract PatientID from the first DICOM file in a folder."""
    if not os.path.exists(dicom_folder):
        raise FileNotFoundError(f"Folder not found: {dicom_folder}")

    files = os.listdir(dicom_folder)
    if not files:
        raise FileNotFoundError(f"No DICOM files found in {dicom_folder}")

    first = files[0]
    ds = pydicom.dcmread(os.path.join(dicom_folder, first), stop_before_pixels=True)
    return ds.PatientID

def extract_patient_id_and_timepoint(dicom_folder):
    """
    Extracts PatientID and follow-up timepoint from the first DICOM file.
    Expected PatientID format: 'OB0023 1yr' or 'OB0023 2yr'
    
    Returns:
        patient_id (str)
        timepoint (str or None)
    """
    if not os.path.exists(dicom_folder):
        raise FileNotFoundError(f"Folder not found: {dicom_folder}")

    files = [f for f in os.listdir(dicom_folder) if f.lower().endswith(".dcm")]
    if not files:
        raise FileNotFoundError(f"No DICOM files found in {dicom_folder}")

    first = os.path.join(dicom_folder, files[0])
    ds = pydicom.dcmread(first, stop_before_pixels=True)

    pid_raw = ds.get("PatientID")
    if pid_raw is None:
        raise ValueError("PatientID (0010,0020) not found in DICOM header")

    parts = pid_raw.split()
    if len(parts) == 1:
        return parts[0], None

    return parts[0], parts[1]

def verify_dose_patient_id(baseline_folder, dose_folder):
    """Ensure T1 and Dose DICOMs belong to the same patient."""
    if not os.path.exists(baseline_folder):
        raise FileNotFoundError(f"Baseline folder not found: {baseline_folder}")
    if not os.path.exists(dose_folder):
        raise FileNotFoundError(f"Dose folder not found: {dose_folder}")

    pid_base = extract_patient_id(baseline_folder)
    pid_dose = extract_patient_id(dose_folder)

    if pid_base != pid_dose:
        raise ValueError(f"PatientID mismatch: baseline={pid_base} vs dose={pid_dose}")

    print(f"\n Verified Dose PatientID match: {pid_base}")
    return pid_base

def verify_followup_patient_id(baseline_folder, followup_folder):
    """Ensure follow-up DICOMs belong to the same patient as baseline."""
    if not os.path.exists(baseline_folder):
        raise FileNotFoundError(f"Baseline folder not found: {baseline_folder}")
    if not os.path.exists(followup_folder):
        raise FileNotFoundError(f"Follow-up folder not found: {followup_folder}")

    pid_base = extract_patient_id(baseline_folder)
    pid_fu, timepoint = extract_patient_id_and_timepoint(followup_folder)

    if pid_base != pid_fu:
        raise ValueError(
            f"Follow-up PatientID mismatch: baseline={pid_base} vs followup={pid_fu}"
        )

    print(f"\n Verified Follow-up PatientID match: {pid_fu} (timepoint={timepoint})")
    return pid_fu, timepoint