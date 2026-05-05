from pathlib import Path
import pydicom
import shutil, os
import subprocess

from pipelines.pipeline_base import PipelineBase
from utils.checks import check_file, check_nifti, check_mask, check_slice_count
from utils.hdbet import run_hdbet
from utils.preprocess import preprocess_fuimage
from utils.resample import resample_zscore
from utils.nifti_convert import dicom_to_nifti

class FollowupPipeline(PipelineBase):

    """Pipeline for converting followuo MR DICOMs to NIfTI,  skull-stripping, register to baseline t1,
    preprocessing, and resampling."""

    def __init__(self, *, img_folder, output_dir,
                 patient_id, timepoint, 
                 docker_image="plastimatch_modified:latest"):

        super().__init__(patient_id=patient_id, output_dir=output_dir)

        # Convert to Path
        self.img_path = Path(img_folder)
        self.timepoint = timepoint
        self.docker_image = docker_image

        self.ants_script = "/opt/ants/bin/antsRegistrationSyN.sh"
        self.apply_transforms = "/opt/ants/bin/antsApplyTransforms"
        self.threads = 16

        self.baseline_pre = self.raw_path(f"baseline_pre_{self.patient_id}.nii.gz")

        # Temporary DICOM copy folder
        self.fu_series_dir = self.raw_dir / f"followup_{self.timepoint}_dicoms"
        self.fu_series_dir.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------
    def _run(self, cmd, env=None):
        """Run a subprocess command with error handling and log output quietly."""
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
    
        if result.stdout:
            self.log(result.stdout.decode())
        if result.stderr:
            self.log(result.stderr.decode())
    
        if result.returncode != 0:
            raise RuntimeError(result.stderr.decode())

    # ---------------------------------------------------------
    def run(self, prefix_mr="MR", device="cpu", gpu_id=None):

        self.log(f"Starting Follow-up Pipeline ({self.timepoint})")

        # Define output paths
        self.followup_nii = self.raw_path(f"followup_{self.timepoint}_{self.patient_id}.nii.gz")
        
        self.followup_ss = self.raw_path(f"followup_{self.timepoint}_ss_{self.patient_id}.nii.gz")
        self.followup_ss_mask = self.raw_path(f"followup_{self.timepoint}_ss_{self.patient_id}_bet.nii.gz")

        self.followup_pre = self.raw_path(f"followup_{self.timepoint}_pre_{self.patient_id}.nii.gz")
        self.followup_mask_pre = self.raw_path(f"followup_{self.timepoint}_brainmask_pre_{self.patient_id}.nii.gz")

        ants_prefix = self.raw_path(f"followup_{self.timepoint}_{self.patient_id}_")
        self.followup_warped = ants_prefix + "Warped.nii.gz"

        self.followup_mask_warped = self.raw_path(
            f"followup_{self.timepoint}_brainmask_{self.patient_id}_Warped.nii.gz"
        )
        self.followup_vd = ants_prefix + "1Warp.nii.gz"
        self.followup_affine = ants_prefix + "0GenericAffine.mat"

        self.followup_resampled = self.proc_path(
            f"followup_{self.timepoint}_resampled_{self.patient_id}.nii.gz"
        )
        self.followup_resampled_mask = self.proc_path(
            f"followup_{self.timepoint}_brainmask_resampled_{self.patient_id}.nii.gz"
        )
        
        # Step 1 - Convert DICOM to NIfTI
        fu_files = [f for f in self.img_path.iterdir() if f.is_file()]
        if not fu_files:
            raise FileNotFoundError(f"No files found in {self.img_path}")
        
        for f in fu_files:
            shutil.copy2(f, self.fu_series_dir / f.name)

        # Convert to NIfTI
        dicom_to_nifti(
            dicom_folder=self.fu_series_dir,
            output_path=self.followup_nii,
        )

        check_file(self.followup_nii)
        check_nifti(self.followup_nii)
        check_slice_count(self.img_path, self.followup_nii)

        # Step 2 - Skull strip
        run_hdbet(
            pipeline=self,
            input_path=self.followup_nii,
            output_path=self.followup_ss,
            device="cuda",
        )

        check_file(self.followup_ss_mask)
        check_mask(self.followup_ss_mask)
     
        # Step 3 - Preprocess (image + mask)
        self.followup_pre, self.followup_mask_pre = preprocess_fuimage(
            input_path=self.followup_ss,
            output_path=self.followup_pre,
            mask_path=self.followup_ss_mask,
            mask_output_path=self.followup_mask_pre,
            do_reorientation=True, 
            do_n4=True,
        )

        # Step 5 - Register followup to baseline
        self._run([
            self.ants_script,
            "-f", self.baseline_pre,
            "-m", self.followup_pre,
            "-o", ants_prefix,
            "-n", str(self.threads)
        ])

        # Step 6 - Apply transforms to followup mask
        self._run([
            self.apply_transforms, 
            "-d", "3",
            "-i", self.followup_mask_pre, 
            "-r", self.followup_warped,
            "-o", self.followup_mask_warped, 
            "-n", "NearestNeighbor", 
            "-t", self.followup_vd,
            "-t", self.followup_affine,
        ])

        check_file(self.followup_warped)

        # Step 7 - Resample + zscore
        resample_zscore(
            input_path=self.followup_warped,
            output_path=self.followup_resampled,
            do_resample=True,
            new_spacing=(1.0, 1.0, 1.0),
            do_zscore=True,
            mask_path=self.followup_mask_warped,
            output_mask_path=self.followup_resampled_mask  
        )
        
        check_file(self.followup_resampled)
        
        return self.followup_resampled