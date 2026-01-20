from fastapi import FastAPI, Depends, Query
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import MeteoPollution
from fastapi_utils.tasks import repeat_every
from sklearn.linear_model import LinearRegression 
import numpy as np
import subprocess
import pandas as pd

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
    rows = db.query(MeteoPollution).order_by(MeteoPollution.time).all()
    return rows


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
# Dernière mesure disponible
# -------------------------
@app.get("/latest")
def latest(db: Session = Depends(get_db)):
    row = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .first()
    )
    return row


# -------------------------
# Statistiques globales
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
# Filtrage par dates
# -------------------------
@app.get("/range")
def get_range(
    start: str = Query(..., description="Date de début (YYYY-MM-DD)"),
    end: str = Query(..., description="Date de fin (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    start_dt = pd.to_datetime(start)
    end_dt = pd.to_datetime(end)

    rows = (
        db.query(MeteoPollution)
        .filter(MeteoPollution.time >= start_dt)
        .filter(MeteoPollution.time <= end_dt)
        .order_by(MeteoPollution.time)
        .all()
    )

    return rows


# -------------------------
# Lancer le pipeline ETL
# -------------------------
@app.post("/run_pipeline")
def run_pipeline():
    try:
        subprocess.run(["python", "-m", "etl.pipeline"], check=True)
        return {"status": "pipeline executed"}
    except Exception as e:
        return {"error": str(e)}


# -------------------------

@app.on_event("startup")
@repeat_every(seconds=3600)  # toutes les heures
def scheduled_pipeline():
    try:
        subprocess.run(["python", "-m", "etl.pipeline"], check=True)
        print("Pipeline exécuté automatiquement")
    except Exception as e:
        print("Erreur pipeline auto :", e)

# -------------------------
# Prédiction PM2.5

@app.get("/predict")
def predict_pm25(db: Session = Depends(get_db)):
    # Récupérer les 200 dernières lignes
    rows = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .limit(200)
        .all()
    )

    if not rows:
        return {"error": "Pas assez de données"}

    # Convertir en DataFrame
    df = pd.DataFrame([{
        "time": r.time,
        "pm2_5": r.pm2_5,
        "pm10": r.pm10,
        "temperature_2m": r.temperature_2m,
        "relativehumidity_2m": r.relativehumidity_2m
    } for r in rows])

    df["hour"] = df["time"].dt.hour

    # Variables explicatives
    X = df[["pm10", "temperature_2m", "relativehumidity_2m", "hour"]]
    y = df["pm2_5"]

    # Modèle
    model = LinearRegression()
    model.fit(X, y)

    # Prédiction pour la prochaine heure
    last = df.iloc[0]
    next_hour = (last["hour"] + 1) % 24

    X_pred = np.array([[last["pm10"], last["temperature_2m"], last["relativehumidity_2m"], next_hour]])
    prediction = model.predict(X_pred)[0]

    return {
        "prediction_pm25_next_hour": round(float(prediction), 2),
        "current_pm25": round(float(last["pm2_5"]), 2)
    }


@app.get("/predict_multi")
def predict_pm25_multi(db: Session = Depends(get_db)):
    # Récupérer les dernières données
    rows = (
        db.query(MeteoPollution)
        .order_by(MeteoPollution.time.desc())
        .limit(200)
        .all()
    )

    if not rows:
        return {"error": "Pas assez de données"}

    df = pd.DataFrame([{
        "time": r.time,
        "pm2_5": r.pm2_5,
        "pm10": r.pm10,
        "temperature_2m": r.temperature_2m,
        "relativehumidity_2m": r.relativehumidity_2m
    } for r in rows])

    df["hour"] = df["time"].dt.hour

    X = df[["pm10", "temperature_2m", "relativehumidity_2m", "hour"]]
    y = df["pm2_5"]

    model = LinearRegression()
    model.fit(X, y)

    # Point de départ
    last = df.iloc[0]
    base_pm10 = last["pm10"]
    base_temp = last["temperature_2m"]
    base_hum = last["relativehumidity_2m"]
    hour = last["hour"]

    predictions = []

    for i in range(1, 7):  # 6 prochaines heures
        hour = (hour + 1) % 24
        X_pred = np.array([[base_pm10, base_temp, base_hum, hour]])
        pred = model.predict(X_pred)[0]

        predictions.append({
            "hour_offset": i,
            "predicted_pm25": round(float(pred), 2)
        })

    return {"predictions": predictions}


# -------------------------
# Carte géographique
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
