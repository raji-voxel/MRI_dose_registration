from pathlib import Path
import shutil
from pipelines.pipeline_base import PipelineBase
from utils.checks import check_file, check_nifti, check_mask, check_slice_count
from utils.nifti_convert import dicom_to_nifti
from utils.hdbet import run_hdbet
from utils.preprocess import preprocess_image
from utils.resample import resample_zscore

class BaselinePipeline(PipelineBase):
    
    """Pipeline for converting baseline MR DICOMs to NIfTI, skull-stripping,
    preprocessing, and resampling."""

    def __init__(self, *, img_folder, output_dir, patient_id,
                 docker_image="plastimatch_modified:latest"):

        super().__init__(patient_id=patient_id, output_dir=output_dir)

        # Convert to Path
        self.img_path = Path(img_folder)
        self.patient_id = patient_id
        self.docker_image = docker_image

        # Temporary MR DICOM copy folder
        self.mr_series_dir = self.raw_dir / "baseline_dicoms"
        self.mr_series_dir.mkdir(parents=True, exist_ok=True)

        # Outputs
        self.baseline_nii = self.raw_path(f"baseline_{self.patient_id}.nii.gz")
        self.baseline_ss = self.raw_path(f"baseline_ss_{self.patient_id}.nii.gz")
        self.baseline_ss_mask = self.raw_path(f"baseline_ss_{self.patient_id}_bet.nii.gz")
        self.baseline_pre = self.raw_path(f"baseline_pre_{self.patient_id}.nii.gz")
        self.baseline_resampled = self.proc_path(f"baseline_resampled_{self.patient_id}.nii.gz")
        self.baseline_resampled_mask = self.proc_path(f"baseline_brainmask_resampled_{self.patient_id}.nii.gz")

    # ---------------------------------------------------------
    def run(self, prefix_mr="MR"):

        self.log("Starting Baseline Pipeline")

        # Step 0 - Copy MR DICOMs
        mr_files = [
            f for f in self.img_path.iterdir()
            if f.is_file() and f.name.startswith("MR")
        ]
        
        if not mr_files:
            raise FileNotFoundError(f"No MR DICOMs found in {self.img_path}")
        
        for f in mr_files:
            shutil.copy2(f, self.mr_series_dir / f.name)

        #Step 1 - Convert DICOM to NIfTI
        dicom_to_nifti(
            dicom_folder=self.mr_series_dir,
            output_path=self.baseline_nii,
        )

        check_file(self.baseline_nii)
        check_nifti(self.baseline_nii)
        check_slice_count(self.mr_series_dir, self.baseline_nii)

        # Step 2 - Skull strip
        run_hdbet(
            pipeline=self,
            input_path=self.baseline_nii,
            output_path=self.baseline_ss,
            device="cuda",
        )

        check_file(self.baseline_ss)
        check_nifti(self.baseline_ss)
        check_file(self.baseline_ss_mask)
        check_mask(self.baseline_ss_mask)

        # Step 3 - Preprocess
        preprocess_image(
            input_path=self.baseline_ss,
            output_path=self.baseline_pre,
            do_reorientation=True,
            do_n4=True,
        )

        check_file(self.baseline_pre)
        check_nifti(self.baseline_pre)

        # Step 4 - Resample + Z-score
        resample_zscore(
            input_path=self.baseline_pre,
            output_path=self.baseline_resampled,
            do_resample=True,
            new_spacing=(1.0, 1.0, 1.0),
            do_zscore=True,
            mask_path=self.baseline_ss_mask,
            output_mask_path=self.baseline_resampled_mask  
        )

        self.log("Baseline pipeline complete")
        return self.baseline_resampled