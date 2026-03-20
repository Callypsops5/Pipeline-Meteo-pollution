import pandas as pd
from sqlalchemy import create_engine

from pyspark.sql import SparkSession
from pyspark.sql.functions import avg


def load_to_postgres(df: pd.DataFrame, table_name: str, db_url: str):
    """
    Charge les données dans PostgreSQL.
    """
    engine = create_engine(db_url)
    df.to_sql(table_name, engine, if_exists="replace", index=False)
    print(f"✅ Données chargées dans PostgreSQL : {table_name}")


def load(engine: str = "pandas"):
    if engine == "pandas":
        print("🔹 Chargement des données Silver (Pandas)...")

        df = pd.read_parquet("etl/silver/cleaned.parquet")

        print("🔹 Calcul KPI (Pandas)...")
        df_kpi = df.groupby("time")[["pm2_5", "pm10"]].mean().reset_index()

        print("💾 Sauvegarde Gold (Pandas)...")
        df_kpi.to_parquet("etl/gold/kpi.parquet", index=False)

        # 🔹 Optionnel : PostgreSQL
        # db_url = "postgresql://user:password@localhost:5432/meteo"
        # load_to_postgres(df_kpi, "pollution_kpi", db_url)

        print("✅ Load Pandas terminé")
        return df_kpi

    elif engine == "spark":
        print("🔹 Chargement des données Silver (Spark)...")
        import os
        os.environ["HADOOP_HOME"] = r"C:\hadoop"
        os.environ["PATH"] = os.environ["PATH"] + r";C:\hadoop\bin"

        spark = (
            SparkSession.builder
            .appName("ETL Spark Transform")
            .config("spark.hadoop.fs.file.impl", "org.apache.hadoop.fs.RawLocalFileSystem")
            .config("spark.hadoop.fs.hdfs.impl", "org.apache.hadoop.hdfs.DistributedFileSystem")
            .getOrCreate()
        )
        df = spark.read.parquet("etl/silver/cleaned_spark.parquet")

        print("🔹 Calcul KPI (Spark)...")
        df_kpi = df.groupBy("time").agg(
            avg("pm2_5").alias("pm2_5"),
            avg("pm10").alias("pm10")
        )

        print("💾 Sauvegarde Gold (Spark)...")
        df_kpi.write.mode("overwrite").parquet("etl/gold/kpi_spark.parquet")

        print("✅ Load Spark terminé")
        return df_kpi

    else:
        raise ValueError("engine must be 'pandas' or 'spark'")
