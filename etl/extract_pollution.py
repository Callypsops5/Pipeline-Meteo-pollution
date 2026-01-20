import requests
import pandas as pd

def fetch_pollution_data(latitude=48.8566, longitude=2.3522):
    """
    Récupère les données de pollution via l'API Open-Meteo Air Quality.
    API gratuite, stable, sans clé.
    """

    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={latitude}&longitude={longitude}"
        "&hourly=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide"
    )

    print(f"📡 Appel API pollution : {url}")

    response = requests.get(url)
    response.raise_for_status()  # lève une erreur si API KO

    data = response.json()

    # Vérification minimale
    if "hourly" not in data or "time" not in data["hourly"]:
        raise ValueError("Format inattendu dans la réponse Open‑Meteo Air Quality")

    hourly = data["hourly"]

    # Conversion en DataFrame
    df = pd.DataFrame({
        "datetime": hourly["time"],
        "pm10": hourly.get("pm10"),
        "pm2_5": hourly.get("pm2_5"),
        "carbon_monoxide": hourly.get("carbon_monoxide"),
        "nitrogen_dioxide": hourly.get("nitrogen_dioxide"),
        "ozone": hourly.get("ozone"),
        "sulphur_dioxide": hourly.get("sulphur_dioxide"),
    })

    # Conversion datetime
    df["datetime"] = pd.to_datetime(df["datetime"])

    print("🌫️ Pollution récupérée :", df.head())

    return df
