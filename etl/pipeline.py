import time

from etl.extract_meteo import extract_meteo
from etl.extract_pollution import extract_pollution
from etl.transform import transform
from etl.load import load


def run_etl(engine: str = "all"):
    start_time = time.time()
    print(f"\n🚀 ETL démarré avec moteur = {engine}")

    if engine in ("pandas", "all"):
        print("\n=== 🐼 Pipeline Pandas ===")
        print("\n📥 Extraction (Pandas)…")
        extract_meteo()
        extract_pollution()

        print("\n🧹 Transformation (Pandas)…")
        transform(engine="pandas")

        print("\n💾 Load (Pandas)…")
        load(engine="pandas")

    if engine in ("spark", "all"):
        print("\n=== 🔥 Pipeline Spark ===")
        # Si tu veux une extraction spécifique Spark, tu peux l’ajouter ici
        print("\n🧹 Transformation (Spark)…")
        transform(engine="spark")

        print("\n💾 Load (Spark)…")
        load(engine="spark")

    end_time = time.time()
    print(f"\n✅ ETL complet terminé en {round(end_time - start_time, 2)} secondes !")
