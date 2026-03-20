from pyspark.sql import SparkSession
from pyspark.sql.functions import avg

spark = SparkSession.builder.appName("ETL Spark").getOrCreate()

# ---------- EXTRACT ----------
def extract_spark():
    print("📥 Extraction Spark…")
    # Ici tu peux lire des fichiers JSON ou API si tu veux
    return None

# ---------- TRANSFORM ----------
def transform_spark():
    print("🔹 Lecture Bronze Spark…")
    df = spark.read.json("etl/bronze/pollution_raw.json")

    print("🧹 Transformation Spark…")
    df = df.withColumn("time", df["time"].cast("timestamp"))

    print("📊 KPI Spark…")
    df_kpi = df.groupBy("time").agg(
        avg("pm2_5").alias("pm2_5"),
        avg("pm10").alias("pm10")
    )

    print("💾 Sauvegarde Gold Spark…")
    df_kpi.write.mode("overwrite").parquet("etl/gold/kpi_spark.parquet")

    return df_kpi

# ---------- LOAD ----------
def load_spark():
    print("💾 Load Spark (placeholder)…")
    print("✅ Load Spark terminé")
