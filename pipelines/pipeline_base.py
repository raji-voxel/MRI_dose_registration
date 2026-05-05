from pathlib import Path
from datetime import datetime

class PipelineBase:
    """
    Base class for all pipelines (T1, Dose, Preprocess).
    Provides:
      - patient directory structure
      - logging helper
      - consistent output paths
    """

    def __init__(self, *, patient_id, output_dir):
        self.patient_id = patient_id

        # Convert output_dir to a Path object
        output_dir = Path(output_dir)

        # Root directory for this patient
        self.root = output_dir / patient_id

        # Subdirectories
        self.raw_dir  = self.root / "raw"
        self.proc_dir = self.root / "resampled"
        self.log_dir  = self.root / "logs"

        # Create directories
        for d in [self.raw_dir, self.proc_dir, self.log_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # Log file for this pipeline
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"{self.__class__.__name__}_{timestamp}.log"

    # ------------------------------------------------------------------
    # Logging helper
    # ------------------------------------------------------------------
    def log(self, message):
        """Write message only to the log file, not terminal."""
        with open(self.log_file, "a") as f:
            f.write(message + "\n")

    # ------------------------------------------------------------------
    # Path helpers
    # ------------------------------------------------------------------
    def raw_path(self, filename):
        """Return full path inside raw/ folder."""
        return str(self.raw_dir / filename)

    def proc_path(self, filename):
        """Return full path inside processed/ folder."""
        return str(self.proc_dir / filename)

    # ------------------------------------------------------------------
    # Abstract run() method
    # ------------------------------------------------------------------
    def run(self):
        raise NotImplementedError("Each pipeline must implement run().")