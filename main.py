from etl.engines.pandas_engine import extract_pandas, transform_pandas, load_pandas

def run_etl(engine="pandas"):
    if engine == "pandas":
        print("🚀 ETL Pandas démarré")
        extract_pandas()
        transform_pandas()
        load_pandas()
        print("✅ ETL Pandas terminé")
    else:
        raise ValueError("Engine non supporté")

if __name__ == "__main__":
    run_etl(engine="pandas")
