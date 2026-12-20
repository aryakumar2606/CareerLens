# Dataset and storage walkthrough

The [candidate-matching-synthetic card by michaelozon](https://huggingface.co/datasets/michaelozon/candidate-matching-synthetic/blob/178ab864dcad9910c5670d43e4bdbbb901a11f18/README.md) declares the [MIT license](https://opensource.org/licenses/MIT). Retain upstream copyright and license notices when redistributing. The revision identifies the cached card. The existing download script follows main, so future exports can differ.

Run commands from the repository root. With datasets and pandas installed, run
`python scripts/download_datasets.py` to replace the local CSV exports from three Parquet files. Skip this if data/raw already contains jobs.csv, resumes.csv and matches.csv. Run `python -m database.db` after changing inputs and restart services. A missing database builds on first read. Without the full trio the importer uses only the tracked random samples (seed 42, 50 jobs and 15 resumes) and supplies no labels. The database directory must be writable.

## How the importer works

1. records() streams multiline CSV fields, checks identifying columns, trims whitespace and drops rows without required IDs, titles or roles, or core skill arrays. Optional blanks become empty strings, empty arrays or unknown years. items() handles quoted NumPy arrays without commas, preserving multiword skills and first occurrences. This parser targets these exports and cannot generally decode embedded escaped quotes.
2. build() writes each entity as JSON keyed by stable ID. The first valid occurrence wins. Distinct IDs survive even when descriptions repeat. JSON keeps the Python record structure intact. A normalized skills join table would support indexed SQL filtering if the catalogue grows.
3. matches joins entities by foreign keys and a composite primary key. A bad reference aborts the transaction. SQLite integrity checking precedes commit. jobs() and resumes() deserialize in ID order. relevant() inverts job-centric annotations to sets per resume.

Local full import yielded 2,500 jobs, 10,000 resumes and 75,000 unique links. The synthetic descriptions contain no employer identities or reviews. Labels reflect constructed skill overlap and a limited list of 30 resumes per job. Unlisted pairs may also fit. Metrics measure recovery of supplied labels and cannot establish career success or real hiring quality.

## Interview questions

**Why use SQLite?** A local file gives transactions and referential integrity without a separate server. Many concurrent writers would favor a server database.

**Why avoid splitting on spaces?** Unit Testing would become two skills. Quoted tokens preserve the intended units.

**Why invert the labels?** A candidate queries jobs. Grouping job IDs by resume lets evaluation check each ranked result by set membership.
