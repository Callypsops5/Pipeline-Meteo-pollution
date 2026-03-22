from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import MeteoPollution

from sklearn.linear_model import LinearRegression
from sklearn.impute import SimpleImputer

import numpy as np
import pandas as pd
from pathlib import Path

app = FastAPI()

Base.metadata.create_all(bind=engine)

# -------------------------
# Health check
# -------------------------
@app.get("/health")
def health():
    return {"status": "ok"}

# -------------------------
# Données brutes
# -------------------------
@app.get("/data")
def get_data(db: Session = Depends(get_db)):
    return db.query(MeteoPollution).order_by(MeteoPollution.time).all()

# -------------------------
# KPI PM2.5 (depuis PostgreSQL)
# -------------------------
@app.get("/kpi")
def get_kpi(db: Session = Depends(get_db)):
    values = db.query(MeteoPollution.pm2_5).all()
    cleaned = [v[0] for v in values if v[0] is not None]

    if not cleaned:
        return {"pm2_5_avg": None}

    return {"pm2_5_avg": sum(cleaned) / len(cleaned)}

# -------------------------
# Dernière mesure
# -------------------------
@app.get("/latest")
def latest(db: Session = Depends(get_db)):
    return (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .first()
    )

# -------------------------
# Stats globales
# -------------------------
@app.get("/stats")
def stats(db: Session = Depends(get_db)):
    rows = db.query(MeteoPollution).all()

    pm25 = [r.pm2_5 for r in rows if r.pm2_5 is not None]
    pm10 = [r.pm10 for r in rows if r.pm10 is not None]

    return {
        "pm2_5": {
            "min": min(pm25) if pm25 else None,
            "max": max(pm25) if pm25 else None,
            "avg": sum(pm25) / len(pm25) if pm25 else None,
        },
        "pm10": {
            "min": min(pm10) if pm10 else None,
            "max": max(pm10) if pm10 else None,
            "avg": sum(pm10) / len(pm10) if pm10 else None,
        }
    }

# -------------------------
# Filtrage dates
# -------------------------
@app.get("/range")
def get_range(
    start: str = Query(...),
    end: str = Query(...),
    db: Session = Depends(get_db)
):
    start_dt = pd.to_datetime(start)
    end_dt = pd.to_datetime(end)

    return (
        db.query(MeteoPollution)
        .filter(MeteoPollution.time >= start_dt)
        .filter(MeteoPollution.time <= end_dt)
        .order_by(MeteoPollution.time)
        .all()
    )

# -------------------------
# PRÉDICTION PM2.5 (1h)
# -------------------------
@app.get("/predict")
def predict_pm25(db: Session = Depends(get_db)):

    rows = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .limit(200)
        .all()
    )

    if len(rows) < 10:
        return {"error": "Pas assez de données pour prédire"}

    df = pd.DataFrame([{
        "time": r.time,
        "pm2_5": r.pm2_5,
        "pm10": r.pm10,
        "temperature_2m": r.temperature_2m,
        "relativehumidity_2m": r.relativehumidity_2m
    } for r in rows])

    df["hour"] = df["time"].dt.hour

    features = ["pm10", "temperature_2m", "relativehumidity_2m", "hour"]
    X = df[features]
    y = df["pm2_5"]

    if X.isnull().all().any():
        return {"error": "Données invalides pour la prédiction"}

    imputer = SimpleImputer(strategy="median")
    X_imp = imputer.fit_transform(X)

    model = LinearRegression()
    model.fit(X_imp, y)

    last = df.iloc[0]
    next_hour = (last["hour"] + 1) % 24

    X_pred = np.array([[last["pm10"], last["temperature_2m"], last["relativehumidity_2m"], next_hour]])
    X_pred_imp = imputer.transform(X_pred)

    prediction = model.predict(X_pred_imp)[0]

    return {
        "current_pm25": round(float(last["pm2_5"]), 2),
        "prediction_pm25_next_hour": round(float(prediction), 2)
    }

# -------------------------
# PRÉDICTION MULTI-HEURES
# -------------------------
@app.get("/predict_multi")
def predict_pm25_multi(db: Session = Depends(get_db)):

    rows = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .limit(200)
        .all()
    )

    if len(rows) < 10:
        return {"error": "Pas assez de données"}

    df = pd.DataFrame([{
        "time": r.time,
        "pm2_5": r.pm2_5,
        "pm10": r.pm10,
        "temperature_2m": r.temperature_2m,
        "relativehumidity_2m": r.relativehumidity_2m
    } for r in rows])

    df["hour"] = df["time"].dt.hour

    features = ["pm10", "temperature_2m", "relativehumidity_2m", "hour"]
    X = df[features]
    y = df["pm2_5"]

    imputer = SimpleImputer(strategy="median")
    X_imp = imputer.fit_transform(X)

    model = LinearRegression()
    model.fit(X_imp, y)

    last = df.iloc[0]

    base_pm10 = last["pm10"]
    base_temp = last["temperature_2m"]
    base_hum = last["relativehumidity_2m"]
    hour = last["hour"]

    predictions = []

    for i in range(1, 7):
        hour = (hour + 1) % 24
        X_pred = np.array([[base_pm10, base_temp, base_hum, hour]])
        X_pred_imp = imputer.transform(X_pred)
        pred = model.predict(X_pred_imp)[0]

        predictions.append({
            "hour_offset": i,
            "predicted_pm25": round(float(pred), 2)
        })

    return {"predictions": predictions}

# -------------------------
# Carte
# -------------------------
@app.get("/map")
def map_points(db: Session = Depends(get_db)):
    rows = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .limit(50)
        .all()
    )

    return [{
        "time": r.time,
        "pm2_5": r.pm2_5,
        "pm10": r.pm10,
        "lat": r.latitude,
        "lon": r.longitude
    } for r in rows]

# -------------------------
# KPI Gold (Parquet)
# -------------------------
from pathlib import Path
import numpy as np
from fastapi import HTTPException

GOLD_KPI_PATH = Path("etl") / "gold" / "kpi.parquet"


def _read_gold_kpi() -> pd.DataFrame:
    if not GOLD_KPI_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Fichier Gold KPI introuvable : {GOLD_KPI_PATH}",
        )

    df = pd.read_parquet(GOLD_KPI_PATH)

    if df.empty:
        raise HTTPException(
            status_code=404,
            detail="Le fichier Gold KPI est vide. Lance d'abord l'ETL (python main.py).",
        )

    # 🔥 Conversion AGRESSIVE pour éliminer tous les NaN
    df = df.astype(object)              # <-- clé : empêcher Pandas de remettre des NaN
    df = df.replace({np.nan: None})     # <-- conversion JSON-safe

    return df


@app.get("/gold/kpi")
def gold_kpi():
    df = _read_gold_kpi()
    return df.to_dict(orient="records")


@app.get("/gold/kpi/day")
def gold_kpi_by_day():
    df = _read_gold_kpi()

    if "date" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="La colonne 'date' est absente du fichier Gold KPI.",
        )

    df = df.set_index("date")
    return df.to_dict(orient="index")

@app.get("/gold/kpi/latest")
def gold_kpi_latest():
    df = _read_gold_kpi()

    if "date" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="La colonne 'date' est absente du fichier Gold KPI.",
        )

    # On trie par date et on prend la dernière
    df_sorted = df.sort_values("date")
    last = df_sorted.iloc[-1]

    return {
        "date": last["date"],
        "pm2_5": last["pm2_5"],
        "pm10": last["pm10"],
    }

@app.get("/gold/kpi/summary")
def gold_kpi_summary():
    df = _read_gold_kpi()

    # On convertit en numérique pour ignorer les None
    pm25 = pd.to_numeric(df["pm2_5"], errors="coerce")
    pm10 = pd.to_numeric(df["pm10"], errors="coerce")

    return {
        "pm2_5": {
            "min": float(pm25.min()) if pm25.notna().any() else None,
            "max": float(pm25.max()) if pm25.notna().any() else None,
            "avg": float(pm25.mean()) if pm25.notna().any() else None,
        },
        "pm10": {
            "min": float(pm10.min()) if pm10.notna().any() else None,
            "max": float(pm10.max()) if pm10.notna().any() else None,
            "avg": float(pm10.mean()) if pm10.notna().any() else None,
        },
    }
