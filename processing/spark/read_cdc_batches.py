
from pyspark.sql import SparkSession
from pathlib import Path


# =====================================
# CONFIGURATION
# =====================================

STAGING_PATH = "/opt/dataforge/cdc_staging"


# =====================================
# SPARK SESSION
# =====================================

spark = (
    SparkSession.builder
    .appName("DataForge-CDC-JSONL-Reader")
    .getOrCreate()
)

print("=" * 60)
print("DATALAB DATAFORGE - SPARK CDC READER")
print("=" * 60)


# =====================================
# DISCOVER JSONL BATCHES
# =====================================

staging_dir = Path(STAGING_PATH)

if not staging_dir.exists():
    raise FileNotFoundError(
        f"Staging directory not found: {STAGING_PATH}"
    )

batch_files = list(staging_dir.glob("*.jsonl"))

if not batch_files:
    print("No CDC batches available.")
    spark.stop()
    raise SystemExit(0)

print("Available CDC batches:", len(batch_files))


# =====================================
# READ JSONL INTO DATAFRAME
# =====================================

df = (
    spark.read
    .option("multiLine", "false")
    .option("inferSchema", "true")
    .json(STAGING_PATH)
)


# =====================================
# VALIDATE DATAFRAME
# =====================================

print("\nDataFrame Schema:")
df.printSchema()

print("\nCDC Records:")
df.show(20, truncate=False)

print("\nTotal records:", df.count())


# =====================================
# CDC OPERATION SUMMARY
# =====================================

if "__$operation" in df.columns:

    print("\nCDC Operation Summary:")

    (
        df.groupBy("__$operation")
        .count()
        .orderBy("__$operation")
        .show()
    )


# =====================================
# COMPLETION
# =====================================

print("Spark successfully read CDC JSONL batches.")

spark.stop()
