import pandas as pd
from etl.extract_meteo import extract_meteo
from etl.extract_pollution import extract_pollution
from etl.transform import clean_meteo, clean_pollution, merge_datasets

# ---------- EXTRACT ----------
def extract_pandas():
    print("📥 Extraction Pandas…")
    extract_meteo()
    extract_pollution()

# ---------- TRANSFORM ----------
def transform_pandas():
    print("🔹 Chargement Bronze…")

    df_meteo = pd.read_json("etl/bronze/meteo_raw.json")
    df_pollution = pd.read_json("etl/bronze/pollution_raw.json")

    print("🧹 Nettoyage…")
    df_meteo = clean_meteo(df_meteo)
    df_pollution = clean_pollution(df_pollution)

    print("🔗 Fusion…")
    df = merge_datasets(df_meteo, df_pollution)

    print("💾 Sauvegarde Silver…")
    df.to_parquet("etl/silver/cleaned.parquet", index=False)

    return df

# ---------- LOAD ----------
def load_pandas():
    print("🔹 Lecture Silver…")
    df = pd.read_parquet("etl/silver/cleaned.parquet")

    if df.empty:
        print("❌ Silver est vide, impossible de générer Gold.")
        return pd.DataFrame()

    print("📊 Calcul KPI journaliers…")
    df["date"] = df["time"].dt.date

    df_kpi = (
        df.groupby("date")[["pm2_5", "pm10"]]
        .mean()
        .reset_index()
    )

    print("💾 Sauvegarde Gold…")
    df_kpi.to_parquet("etl/gold/kpi.parquet", index=False)

    print("✅ Load Pandas terminé :", len(df_kpi), "lignes")
    return df_kpi
