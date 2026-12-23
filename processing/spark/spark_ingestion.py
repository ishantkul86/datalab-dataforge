
from pyspark.sql import SparkSession
from read_cdc import read_cdc


def create_spark_session():
    return (
        SparkSession.builder
        .appName("DataLab-DataForge-CDC")
        .getOrCreate()
    )


def pandas_to_spark(spark, pandas_df):
    if pandas_df.empty:
        print("No CDC records found.")
        return None

    spark_df = spark.createDataFrame(pandas_df)

    return spark_df


def main():
    print("Starting DataLab DataForge CDC ingestion")

    # Extract CDC data from SQL Server
    pandas_df = read_cdc()

    if pandas_df.empty:
        print("No records to process.")
        return

    # Create Spark session
    spark = create_spark_session()

    # Convert Pandas to Spark DataFrame
    spark_df = pandas_to_spark(spark, pandas_df)

    if spark_df is not None:
        print("Spark DataFrame created successfully")

        spark_df.printSchema()
        spark_df.show(20, truncate=False)

        print(f"Total CDC records: {spark_df.count()}")

    spark.stop()


if __name__ == "__main__":
    main()
