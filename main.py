from pipelines.run_pipeline import PipelineManager

##Input CSV contains DICOM folder paths in columns: Baseline, yr1, yr2
CSV_PATH = "input.csv"

##Path to outputfolder
OUTPUT_DIR = "/output/folder"

if __name__ == "__main__":
    manager = PipelineManager(OUTPUT_DIR, CSV_PATH)
    manager.run_all(start=0, stop=1)