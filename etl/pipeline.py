from etl.extract_meteo import fetch_meteo_data
from etl.extract_pollution import fetch_pollution_data
from etl.transform import clean_meteo, clean_pollution, merge_datasets
from etl.load import load_to_postgres

def run_pipeline():
    print("📥 Extraction...")
    meteo = fetch_meteo_data(latitude=48.8566, longitude=2.3522)
    pollution = fetch_pollution_data()

    print("🧹 Transformation...")
    meteo_clean = clean_meteo(meteo)
    pollution_clean = clean_pollution(pollution)
    merged = merge_datasets(meteo_clean, pollution_clean)

    # 🆕 Ajout des coordonnées pour la carte
    merged["latitude"] = 48.8566
    merged["longitude"] = 2.3522

    print("💾 Chargement...")
    load_to_postgres(
        df=merged,
        table_name="meteo_pollution",
        db_url="postgresql://postgres:applicato@db:5432/meteo"
    )

    print("✅ Pipeline terminé.")

if __name__ == "__main__":
    run_pipeline()
