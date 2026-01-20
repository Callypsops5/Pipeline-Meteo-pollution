import pandas as pd

def clean_meteo(df: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoyage et formatage des données météo.
    """
    df = df.copy()
    df["time"] = pd.to_datetime(df["time"])
    return df


def clean_pollution(df: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoyage et formatage des données pollution.
    """
    df = df.copy()

    # Nouveau format Open-Meteo : colonne "datetime"
    if "datetime" in df.columns:
        df["datetime"] = pd.to_datetime(df["datetime"])

    return df


def merge_datasets(df_meteo: pd.DataFrame, df_pollution: pd.DataFrame) -> pd.DataFrame:
    """
    Fusion météo + pollution sur l'heure + nettoyage des colonnes.
    """

    # Harmonisation des noms de colonnes
    if "datetime" in df_pollution.columns:
        df_pollution = df_pollution.rename(columns={"datetime": "time"})

    df_pollution["time"] = df_pollution["time"].dt.floor("h")
    df_meteo["time"] = df_meteo["time"].dt.floor("h")

    merged = pd.merge(df_meteo, df_pollution, on="time", how="inner")

    # --- Nettoyage des colonnes _x / _y ---

    # Renommer les colonnes Open-Meteo
    merged = merged.rename(columns={
        "pm10_y": "pm10",
        "pm2_5_y": "pm2_5"
    })

    # Supprimer les anciennes colonnes inutiles
    drop_cols = [col for col in ["pm10_x", "pm2_5_x"] if col in merged.columns]
    merged = merged.drop(columns=drop_cols)

    return merged
