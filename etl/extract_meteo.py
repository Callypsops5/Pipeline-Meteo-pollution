import requests
import pandas as pd

def fetch_meteo_data(latitude: float, longitude: float) -> pd.DataFrame:
    """
    Récupère les données météo depuis l'API Open-Meteo.
    """
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&hourly=temperature_2m,relativehumidity_2m,pm10,pm2_5"
    )

    response = requests.get(url)
    response.raise_for_status()

    data = response.json()
    return pd.DataFrame(data["hourly"])
