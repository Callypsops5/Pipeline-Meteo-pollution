import requests
import pandas as pd

def fetch_meteo_data(latitude: float, longitude: float) -> pd.DataFrame:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&hourly=temperature_2m,relativehumidity_2m"
    )

    response = requests.get(url)
    response.raise_for_status()

    data = response.json()
    return pd.DataFrame(data["hourly"])


def extract_meteo():
    print("🔹 Extraction météo...")

    latitude = 43.8367   # Nîmes
    longitude = 4.3601

    df = fetch_meteo_data(latitude, longitude)

    df.to_json("etl/bronze/meteo_raw.json", orient="records")

    print("✅ Données météo sauvegardées (Bronze)")