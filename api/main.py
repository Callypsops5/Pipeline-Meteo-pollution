from fastapi import FastAPI, Depends, Query
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import MeteoPollution

from fastapi_utils.tasks import repeat_every

from sklearn.linear_model import LinearRegression
from sklearn.impute import SimpleImputer

import numpy as np
import pandas as pd
import subprocess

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
# KPI PM2.5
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
# Pipeline ETL manuel
# -------------------------
@app.post("/run_pipeline")
def run_pipeline():
    try:
        subprocess.run(["python", "-m", "etl.pipeline"], check=True)
        return {"status": "pipeline executed"}
    except Exception as e:
        return {"error": str(e)}

# -------------------------
# Pipeline auto
# -------------------------
@app.on_event("startup")
@repeat_every(seconds=3600)
def scheduled_pipeline():
    try:
        subprocess.run(["python", "-m", "etl.pipeline"], check=True)
        print("Pipeline auto exécuté")
    except Exception as e:
        print("Erreur pipeline auto :", e)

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
