from pathlib import Path
import csv
import traceback
import time

from utils.patient_id import (
    extract_patient_id,
    extract_patient_id_and_timepoint,
    verify_dose_patient_id,
    verify_followup_patient_id
)

from pipelines.baseline_pipeline import BaselinePipeline
from pipelines.dose_pipeline import DosePipeline
from pipelines.followup_pipeline import FollowupPipeline

class PipelineManager:

    def __init__(self, output_dir, csv_path):
        self.output_dir = output_dir
        self.csv_path = csv_path

    # ---------------------------------------------------------
    def run_case(self, baseline_folder, fu1_folder=None, fu2_folder=None):
    
        # Extract baseline PatientID
        patient_id = extract_patient_id(baseline_folder)
        print(f"\n=== Processing {patient_id} ===")
    
        # Shared config for Baseline and Dose pipelines
        config = dict(
            img_folder=baseline_folder,
            output_dir=self.output_dir,
            patient_id=patient_id
        )
    
        case_start = time.time()   # <-- total case timer
    
        try:
            # ------------------- T1 PIPELINE -------------------
            print("\n--- Running Baseline Pipeline ---")
            t0 = time.time()
            t1 = BaselinePipeline(**config)
            t1.run()
            print(f"Baseline Pipeline finished in {time.time() - t0:.2f} seconds")
    
            # ------------------- DOSE PIPELINE -------------------
            baseline_folder = Path(baseline_folder)
            dose_exists = any(f.name.startswith("RD") for f in baseline_folder.iterdir())

            if dose_exists:
                verify_dose_patient_id(baseline_folder, baseline_folder)
    
                print("\n--- Running Dose Pipeline ---")
                t0 = time.time()
                dose = DosePipeline(**config)
                dose.run()
                print(f"Dose Pipeline finished in {time.time() - t0:.2f} seconds")
            else:
                print("No dose found - skipping Dose Pipeline")
    
            # ------------------- FOLLOW-UP PIPELINES -------------------
            for fu_folder in [fu1_folder, fu2_folder]:
                if not fu_folder:
                    continue

                fu_folder = Path(fu_folder)
                if not fu_folder.exists():
                    print(f"Follow-up folder missing: {fu_folder} - skipping")
                    continue
    
                pid_fu, tp = verify_followup_patient_id(baseline_folder, fu_folder)
    
                fu_config = dict(
                    img_folder=fu_folder,
                    output_dir=self.output_dir,
                    patient_id=pid_fu,
                    timepoint=tp
                )
    
                print(f"\n--- Running Follow-up Pipeline ({tp}) ---")
                t0 = time.time()
                fu_pipe = FollowupPipeline(**fu_config)
                fu_pipe.run()
                print(f"Follow-up {tp} finished in {time.time() - t0:.2f} seconds")
    
        except Exception:
            print(f"\n!!! Case {patient_id} FAILED !!!")
            traceback.print_exc()
    
        finally:
            total_time = time.time() - case_start
            print(f"\n=== Case {patient_id} completed in {total_time:.2f} seconds ===")

    # ---------------------------------------------------------
    def run_all(self, start=0, stop=None):

        with open(self.csv_path, newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            reader.fieldnames = [h.strip() for h in reader.fieldnames]

            rows = list(reader)

            if stop is None:
                stop = len(rows)

            for row in rows[start:stop]:
                baseline = row.get("Baseline")
                fu1 = row.get("yr1")
                fu2 = row.get("yr2")

                if not baseline:
                    print("Skipping empty baseline entry")
                    continue

                self.run_case(baseline, fu1, fu2)