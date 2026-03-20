# main.py à la racine
from etl.extract_meteo import extract_meteo
from etl.extract_pollution import extract_pollution
from etl.transform import transform
from etl.load import load
from etl.spark.etl_spark import run_spark_etl
import time

def run_etl():
    start_time = time.time()
    print("\n🔹 ETL démarré…")

    # ---------- ETL Pandas ----------
    print("\n📥 Extraction (Pandas)…")
    extract_meteo()
    extract_pollution()

    print("\n🧹 Transformation (Pandas)…")
    transform()

    print("\n💾 Load (Pandas)…")
    load()

    # ---------- ETL PySpark ----------
    print("\n🔥 ETL PySpark (Bronze → Silver → Gold)…")
    run_spark_etl()

    end_time = time.time()
    print(f"\n✅ ETL complet terminé en {round(end_time - start_time, 2)} secondes !")

if __name__ == "__main__":
    run_etl()