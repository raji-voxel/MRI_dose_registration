import os
import subprocess

def run_hdbet(pipeline, input_path, output_path, device="cpu", gpu_id=None):
    """
    Runs HD-BET silently, streaming all output to the pipeline log.
    Terminal output is suppressed.
    """
    env = os.environ.copy()
    if device == "cuda" and gpu_id is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)

    cmd = [
        "hd-bet",
        "-i", input_path,
        "-o", output_path,
        "--save_bet_mask",
        "-device", device
    ]

    # Run HD-BET and capture all output
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env
    )

    # Stream each line to the pipeline log (no terminal output)
    for line in process.stdout:
        pipeline.log(line.rstrip())

    process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"HD-BET failed with exit code {process.returncode}")

    pipeline.log(f"HD-BET complete: {output_path}")
    return output_path