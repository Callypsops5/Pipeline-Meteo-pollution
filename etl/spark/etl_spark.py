from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp, avg

# ---------------------------------------------------------
#  Spark ETL : Bronze → Silver → Gold
# ---------------------------------------------------------

def run_spark_etl():
    spark = (
        SparkSession.builder
        .appName("ETL Spark")
        .config("spark.hadoop.fs.file.impl", "org.apache.hadoop.fs.RawLocalFileSystem")
        .getOrCreate()
    )

    print("🔹 Lecture Bronze (Spark)…")

    df_meteo = spark.read.json("/app/bronze/meteo_raw.json")
    df_pollution = spark.read.json("/app/bronze/pollution_raw.json")

    print("🧹 Nettoyage (Spark)…")

    df_meteo = df_meteo.withColumn("time", to_timestamp(col("time")))

    if "datetime" in df_pollution.columns:
        df_pollution = df_pollution.withColumnRenamed("datetime", "time")

    df_pollution = df_pollution.withColumn("time", to_timestamp(col("time")))

    print("🔗 Fusion (Spark)…")

    df = df_meteo.join(df_pollution, on="time", how="inner")

    print("💾 Sauvegarde Silver (Spark)…")

    df.write.mode("overwrite").parquet("/app/silver/cleaned_spark.parquet")

    print("📊 Calcul KPI (Spark)…")

    df_kpi = df.groupBy("time").agg(
        avg("pm2_5").alias("pm2_5"),
        avg("pm10").alias("pm10")
    )

    print("💾 Sauvegarde Gold (Spark)…")

    df_kpi.write.mode("overwrite").parquet("/app/gold/kpi_spark.parquet")

    print("✅ ETL Spark terminé !")


if __name__ == "__main__":
    run_spark_etl()
