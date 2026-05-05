### Registration and Preprocessing Pipeline for Longitudinal MRI and Dose Grids

This repository provides a simple pipeline to process longitudinal MRI data from DICOM folders using a CSV-driven workflow.

The pipeline reads a CSV file containing paths to DICOM folders for multiple timepoints (e.g., baseline, year 1, year 2), and processes them using a centralized pipeline manager.

It is designed for:
    Longitudinal MRI studies
    Batch processing of multiple subjects
    Consistent preprocessing across timepoints

### What the Pipeline Does:

For each subject and timepoint, the pipeline performs:

1. DICOM to NIfTI conversion
Converts raw DICOM folders into NIfTI format

2. Registration (for Dose grids and follow-up scans)
Registers Dose grids, follow-up scans (e.g., year 1, year 2) to baseline
    
3. Preprocessing steps
Skull stripping
Re-orient to RAS
N4 bias field correction
Resampling to 1×1×1 mm resolution
Z-score intensity normalization

### The input is a CSV file with columns containing paths to DICOM directories:

Baseline,yr1,yr2
/path/to/subj1/baseline,/path/to/subj1/yr1,/path/to/subj1/yr2
/path/to/subj2/baseline,/path/to/subj2/yr1,/path/to/subj2/yr2

Each row corresponds to one subject
Each column corresponds to a timepoint
Paths must point to valid DICOM folders

### How to run
python main.py

### Notes
Ensure all DICOM directories are complete and correctly structured. Baseline directory will have both baseline MRI and Dosegrids
Registration is always performed relative to the baseline scan
Output quality depends on input consistency across timepoints
