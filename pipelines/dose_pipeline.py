from pathlib import Path
import pydicom

from pipelines.pipeline_base import PipelineBase
from utils.checks import check_file, check_nifti
from utils.plastimatch import (
    convert_dose, resample, add_doses, warp, warp_mask, invert_transform, apply_mask
)
from utils.preprocess import preprocess_image
from utils.resample import resample_zscore


class DosePipeline(PipelineBase):

    """Pipeline for converting Dosegrid DICOMs to NIfTI, regiter the baseline t1, skull-stripping,
    and resampling."""

    def __init__(self, *, img_folder, output_dir, patient_id, docker_image="plastimatch_modified:latest"):

        super().__init__(patient_id=patient_id, output_dir=output_dir)

        # Convert to Path
        self.img_path = Path(img_folder)
        self.patient_id = patient_id
        self.docker_image = docker_image
        
        # Inputs from baseline
        self.baseline_nii  = self.raw_path(f"baseline_{self.patient_id}.nii.gz")
        self.baseline_ss   = self.raw_path(f"baseline_ss_{self.patient_id}.nii.gz")
        self.baseline_ss_mask = self.raw_path(f"baseline_ss_{self.patient_id}_bet.nii.gz")

        # Transform paths
        self.xf_in  = self.raw_path("SpatialRegistration.txt")
        self.xf_out = self.raw_path("SpatialRegistration_inv.txt")

        # Final outputs
        self.dose_sum = self.raw_path(f"dose_sum_{patient_id}.nii.gz")
        self.dose_registered = self.raw_path(f"dose_registered_{patient_id}.nii.gz")
        self.dose_ss = self.raw_path(f"dose_ss_{patient_id}.nii.gz")
        self.dose_pre = self.raw_path(f"dose_pre_{patient_id}.nii.gz")
        self.dose_resampled = self.proc_path(f"dose_resampled_{patient_id}.nii.gz")
        
        self.head_dose = None
        self.head_file = None

    # ---------------------------------------------------------
    def has_dose(self, prefix="RD"):
        return any(f.name.startswith(prefix) for f in self.img_path.iterdir())

    # ---------------------------------------------------------
    def align_to_head_dose(self, prefix="RD"):

        self.log("Identifying head dose")

        rd_files = [f.name for f in self.img_path.iterdir() if f.name.startswith(prefix)]
        if not rd_files:
            raise FileNotFoundError("No RD dose files found")

        # Read all RD files
        doses = {f: pydicom.dcmread(self.img_path / f) for f in rd_files}

        def z_extent(ds):
            offsets = ds.get("GridFrameOffsetVector")
            if offsets and len(offsets) > 1:
                return max(offsets) - min(offsets)
            return int(ds.get("NumberOfFrames", 1)) * float(ds.PixelSpacing[0])

        # Pick head dose (smallest z-extent)
        head_file, head_ds = min(doses.items(), key=lambda x: z_extent(x[1]))
        head_series = head_ds.get("SeriesNumber", "N/A")

        self.head_file = head_file
        self.head_dose = self.raw_path(f"RT_Dose_{head_series}_head.nii.gz")

        # Convert head dose
        convert_dose(
            pipeline=self,
            input_dir=self.img_path,
            output_dir=self.raw_dir,
            docker_image=self.docker_image,
            dicom_folder=head_file,
            output_path=self.head_dose
        )

        check_file(self.head_dose)
        check_nifti(self.head_dose)

        self.log(f"Head dose identified: {head_file}")
        self.log("Summing all dose files")

        resampled_paths = [self.head_dose]

        # Process all other doses
        for f, ds in doses.items():
            if f == self.head_file:
                continue

            series = ds.get("SeriesNumber")
            if series is None:
                raise ValueError(f"Missing SeriesNumber in {f}")

            dose_nii = self.raw_path(f"RT_Dose_{series}.nii.gz")
            dose_rs  = self.raw_path(f"RT_Dose_{series}_resampled.nii.gz")

            convert_dose(
                pipeline=self,
                input_dir=self.img_path,
                output_dir=self.raw_dir,
                docker_image=self.docker_image,
                dicom_folder=f,
                output_path=dose_nii
            )

            check_file(dose_nii)
            check_nifti(dose_nii)
            
            # Resample to head dose
            resample(
                pipeline=self,
                raw_dir=self.raw_dir,
                docker_image=self.docker_image,
                input_path=dose_nii,
                output_path=dose_rs,
                fixed_path=self.head_dose
            )

            check_file(dose_rs)
            check_nifti(dose_rs)

            resampled_paths.append(dose_rs)

        # Sum all doses
        add_doses(
            pipeline=self,
            raw_dir=self.raw_dir,
            docker_image=self.docker_image,
            dose_paths=resampled_paths,
            output_path=self.dose_sum
        )

        check_file(self.dose_sum)
        check_nifti(self.dose_sum)

        return self.dose_sum

    # ---------------------------------------------------------
    def warp_dose(self):

        self.log("Warping dose to baseline space")

        check_file(self.baseline_ss)
        check_file(self.baseline_ss_mask)
        
        # Invert transform
        invert_transform(
            pipeline=self,
            raw_dir=self.raw_dir,
            docker_image=self.docker_image,
            xf_in_path=self.xf_in,
            xf_out_path=self.xf_out
        )

        check_file(self.xf_out)

        # Warp dose
        warp(
            pipeline=self,
            raw_dir=self.raw_dir,
            docker_image=self.docker_image,
            input_path=self.dose_sum,
            xf_path=self.xf_out,
            fixed_path=self.baseline_nii,
            output_path=self.dose_registered
        )

        check_file(self.dose_registered)

        # Apply skullstrip mask on dose      
        apply_mask(
            pipeline=self,
            raw_dir=self.raw_dir,
            docker_image=self.docker_image,
            input_path=self.dose_registered,
            mask_path=self.baseline_ss_mask,
            output_path=self.dose_ss,
        )
        
        #Preprocess
        preprocess_image(
            input_path=self.dose_ss,
            output_path=self.dose_pre,
            mask_path=None,
            do_reorientation=True, 
            do_n4=True,
        )
        
        check_file(self.dose_pre)

        # Resample + zscore
        resample_zscore(
            input_path=self.dose_pre,
            output_path=self.dose_resampled,
            do_resample=True,
            new_spacing=(1.0, 1.0, 1.0),
            do_zscore=False,
            mask_path=self.baseline_ss_mask,
        )

        check_file(self.dose_resampled)
        
        return self.dose_resampled

    # ---------------------------------------------------------
    def run(self):
        self.log("Starting Dose Pipeline")
        self.align_to_head_dose()
        final = self.warp_dose()
        self.log("Dose pipeline complete")
        return final