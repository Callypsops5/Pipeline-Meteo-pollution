import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp

# ---------- CLEAN PANDAS ----------

def clean_meteo(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["time"] = pd.to_datetime(df["time"], utc=True)
    df["time"] = df["time"].dt.tz_localize(None)
    return df


def clean_pollution(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Harmoniser le nom de colonne
    if "datetime" in df.columns:
        df = df.rename(columns={"datetime": "time"})

    # Convertir depuis UNIX millisecondes
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    df["time"] = df["time"].dt.tz_localize(None)

    return df


def merge_datasets(df_meteo: pd.DataFrame, df_pollution: pd.DataFrame) -> pd.DataFrame:
    df_meteo = df_meteo.copy()
    df_pollution = df_pollution.copy()

    # Arrondir à l'heure
    df_meteo["time"] = df_meteo["time"].dt.floor("h")
    df_pollution["time"] = df_pollution["time"].dt.floor("h")

    # Fusion tolérante
    merged = pd.merge_asof(
        df_meteo.sort_values("time"),
        df_pollution.sort_values("time"),
        on="time",
        direction="nearest",
        tolerance=pd.Timedelta("1h")
    )

    # Renommer proprement
    if "pm10_y" in merged.columns:
        merged = merged.rename(columns={"pm10_y": "pm10"})
    if "pm2_5_y" in merged.columns:
        merged = merged.rename(columns={"pm2_5_y": "pm2_5"})

    # Supprimer les colonnes dupliquées
    drop_cols = [c for c in merged.columns if c.endswith("_x")]
    merged = merged.drop(columns=drop_cols)

    return merged


# ---------- PIPELINE UNIFIÉ ----------

def transform(engine: str = "pandas"):
    if engine == "pandas":
        print("🔹 Chargement des données Bronze (Pandas)...")

        df_meteo = pd.read_json("etl/bronze/meteo_raw.json")
        df_pollution = pd.read_json("etl/bronze/pollution_raw.json")

        print("🧹 Nettoyage (Pandas)...")
        df_meteo = clean_meteo(df_meteo)
        df_pollution = clean_pollution(df_pollution)

        print("🔗 Fusion des données (Pandas)...")
        df = merge_datasets(df_meteo, df_pollution)

        print("💾 Sauvegarde Silver (Pandas)...")
        df.to_parquet("etl/silver/cleaned.parquet", index=False)

        print("✅ Transform Pandas terminé")
        return df

    elif engine == "spark":
        print("🔹 Chargement des données Bronze (Spark)...")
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

        df_meteo = spark.read.json("etl/bronze/meteo_raw.json")
        df_pollution = spark.read.json("etl/bronze/pollution_raw.json")

        print("🧹 Nettoyage (Spark)...")
        df_meteo = df_meteo.withColumn("time", to_timestamp(col("time")))
        if "datetime" in df_pollution.columns:
            df_pollution = df_pollution.withColumnRenamed("datetime", "time")
        df_pollution = df_pollution.withColumn("time", to_timestamp(col("time")))

        print("🔗 Fusion des données (Spark)...")
        df = df_meteo.join(df_pollution, on="time", how="inner")

        print("💾 Sauvegarde Silver (Spark)...")
        df.write.mode("overwrite").parquet("etl/silver/cleaned_spark.parquet")

        print("✅ Transform Spark terminé")
        return df

    else:
        raise ValueError("engine must be 'pandas' or 'spark'")
