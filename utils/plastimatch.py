import os
import subprocess

# ------------------------------
# Core Plastimatch Runner
# ------------------------------
def run_plastimatch(pipeline, input_dir, output_dir, docker_image, args):
    """
    Run Plastimatch via Docker, log all output to the pipeline log,
    and suppress terminal output.
    
    Parameters:
    - pipeline: PipelineBase instance (for logging)
    - input_dir: host path mapped to /data in Docker
    - output_dir: host path mapped to /out in Docker
    - docker_image: Plastimatch Docker image
    - args: list of plastimatch command arguments
    """
    cmd = [
        "docker", "run", "--rm",
        "-u", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{input_dir}:/data",
        "-v", f"{output_dir}:/out",
        docker_image,
        "plastimatch"
    ] + args

    #pipeline.log(f"Running Plastimatch command: {' '.join(cmd)}")

    # Capture stdout/stderr
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    # Write every line to the log (no print to terminal)
    for line in process.stdout:
        pipeline.log(line.rstrip())

    process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"Plastimatch failed with return code {process.returncode}")


# ------------------------------
# Plastimatch Helper Functions
# ------------------------------

def convert_nifti(pipeline, input_dir, output_dir, docker_image, dicom_folder, output_path):
    output_name = os.path.basename(output_path)
    args = [
        "convert",
        "--input", f"/data/{dicom_folder}",
        "--output-img", f"/out/{output_name}"
    ]
    run_plastimatch(pipeline, input_dir, output_dir, docker_image, args)


def convert_dose(pipeline, input_dir, output_dir, docker_image, dicom_folder, output_path):
    output_name = os.path.basename(output_path)
    args = [
        "convert",
        "--input", f"/data/{dicom_folder}",
        "--output-dose-img", f"/out/{output_name}"
    ]
    run_plastimatch(pipeline, input_dir, output_dir, docker_image, args)


def resample(pipeline, raw_dir, docker_image, input_path, output_path,
             fixed_path=None, spacing=None, interpolation="linear"):
    args = ["resample", "--input", f"/out/{os.path.basename(input_path)}"]
    if fixed_path:
        args += ["--fixed", f"/out/{os.path.basename(fixed_path)}"]
    if spacing:
        args += ["--spacing", spacing]
    args += [
        "--interpolation", interpolation,
        "--output", f"/out/{os.path.basename(output_path)}"
    ]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)


def add_doses(pipeline, raw_dir, docker_image, dose_paths, output_path):
    args = ["add"] + [f"/out/{os.path.basename(p)}" for p in dose_paths]
    args += ["--output", f"/out/{os.path.basename(output_path)}"]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)


def warp(pipeline, raw_dir, docker_image, input_path, xf_path, fixed_path, output_path):
    args = [
        "warp",
        "--input", f"/out/{os.path.basename(input_path)}",
        "--xf", f"/out/{os.path.basename(xf_path)}",
        "--fixed", f"/out/{os.path.basename(fixed_path)}",
        "--interpolation", "linear",
        "--output-img", f"/out/{os.path.basename(output_path)}"
    ]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)

def warp_mask(pipeline, raw_dir, docker_image, input_path, xf_path, fixed_path, output_path):
    args = [
        "warp",
        "--input", f"/out/{os.path.basename(input_path)}",
        "--xf", f"/out/{os.path.basename(xf_path)}",
        "--fixed", f"/out/{os.path.basename(fixed_path)}",
        "--interpolation", "nn",
        "--output-img", f"/out/{os.path.basename(output_path)}"
    ]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)


def invert_transform(pipeline, raw_dir, docker_image, xf_in_path, xf_out_path):
    args = [
        "xf-invert",
        "--input", f"/out/{os.path.basename(xf_in_path)}",
        "--output", f"/out/{os.path.basename(xf_out_path)}"
    ]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)


def apply_mask(pipeline, raw_dir, docker_image, input_path, mask_path, output_path):
    args = [
        "mask",
        "--input", f"/data/{os.path.basename(input_path)}",
        "--mask", f"/data/{os.path.basename(mask_path)}",
        "--output", f"/data/{os.path.basename(output_path)}"
    ]
    run_plastimatch(pipeline, raw_dir, raw_dir, docker_image, args)