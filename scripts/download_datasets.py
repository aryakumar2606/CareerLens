
from datasets import load_dataset
import pandas as pd
from pathlib import Path

# Project configuration
DATASET_NAME = "michaelozon/candidate-matching-synthetic"

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def download_data(folder_name):

    print(f"\nDownloading {folder_name}...")

    file_url = (
        f"https://huggingface.co/datasets/"
        f"{DATASET_NAME}/resolve/main/"
        f"{folder_name}/train-00000-of-00001.parquet"
    )

    dataset = load_dataset(
        "parquet",
        data_files={"train": file_url},
        split="train"
    )

    df = dataset.to_pandas()

    print(f"Successfully downloaded {len(df)} records")
    print("Columns:", df.columns.tolist())

    return df


def main():

    # Download all three datasets
    resumes = download_data("resumes")
    jobs = download_data("jobs")
    matches = download_data("matches")

    # Save original datasets
    resumes.to_csv(
        RAW_DIR / "resumes.csv", index=False
    )

    jobs.to_csv(
        RAW_DIR / "jobs.csv", index=False
    )

    matches.to_csv(
        RAW_DIR / "matches.csv", index=False
    )

    # Create reproducible samples
    sampled_resumes = resumes.sample(
        n=min(15, len(resumes)),
        random_state=42
    )

    sampled_jobs = jobs.sample(
        n=min(50, len(jobs)),
        random_state=42
    )

    # Save working datasets
    sampled_resumes.to_csv(
        PROCESSED_DIR / "student_profiles.csv",
        index=False
    )

    sampled_jobs.to_csv(
        PROCESSED_DIR / "job_descriptions.csv",
        index=False
    )

    # Summary
    print("\n========== DOWNLOAD SUMMARY ==========")

    print("Total resumes:", len(resumes))
    print("Total jobs:", len(jobs))
    print("Total match records:", len(matches))

    print("Sampled resumes:", len(sampled_resumes))
    print("Sampled jobs:", len(sampled_jobs))

    print("\nAll datasets downloaded successfully!")


if __name__ == "__main__":
    main()
