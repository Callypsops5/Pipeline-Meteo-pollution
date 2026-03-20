import requests
import pandas as pd

def fetch_pollution_data(latitude=43.8367, longitude=4.3601):
    """
    Récupère les données de pollution via l'API Open-Meteo Air Quality.
    """

    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={latitude}&longitude={longitude}"
        "&hourly=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide"
    )

    print(f"📡 Appel API pollution : {url}")

    response = requests.get(url)
    response.raise_for_status()

    data = response.json()

    if "hourly" not in data or "time" not in data["hourly"]:
        raise ValueError("Format inattendu dans la réponse Open-Meteo Air Quality")

    hourly = data["hourly"]

    df = pd.DataFrame({
        "time": hourly["time"],  # 🔥 IMPORTANT (au lieu de datetime)
        "pm10": hourly.get("pm10"),
        "pm2_5": hourly.get("pm2_5"),
        "carbon_monoxide": hourly.get("carbon_monoxide"),
        "nitrogen_dioxide": hourly.get("nitrogen_dioxide"),
        "ozone": hourly.get("ozone"),
        "sulphur_dioxide": hourly.get("sulphur_dioxide"),
    })

    df["time"] = pd.to_datetime(df["time"])

    print("🌫️ Pollution récupérée :", df.head())

    return df


# 🔥 Fonction ETL
def extract_pollution():
    print("🔹 Extraction pollution...")

    df = fetch_pollution_data()

    df.to_json("etl/bronze/pollution_raw.json", orient="records")

    print("✅ Données pollution sauvegardées (Bronze)")