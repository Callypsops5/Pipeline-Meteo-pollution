import streamlit as st
import pandas as pd
import requests
import plotly.express as px

st.set_page_config(page_title="Dashboard Météo & Pollution", layout="wide")

st.title("🌤️ Dashboard Météo & Pollution")
st.write("Bienvenue sur le tableau de bord. Les données proviennent de l’API FastAPI.")

API_URL = "http://api:8000"

# -------------------------
# 🔄 Mettre à jour les données
# -------------------------
st.subheader("🔄 Mise à jour des données")

if st.button("Mettre à jour maintenant"):
    try:
        r = requests.post(f"{API_URL}/run_pipeline")
        if r.status_code == 200:
            st.success("Pipeline exécuté avec succès !")
        else:
            st.error("Erreur lors de l'exécution du pipeline.")
    except Exception as e:
        st.error(f"Erreur lors de l'appel à l'API : {e}")

# -------------------------
# 📡 Données brutes
# -------------------------
st.subheader("📡 Données brutes")

df = None

try:
    response = requests.get(f"{API_URL}/data")
    if response.status_code == 200:
        data = response.json()
        df = pd.DataFrame(data)
        df["time"] = pd.to_datetime(df["time"])
        df = df.sort_values("time")

        st.dataframe(df)

        # -------------------------
        # 📦 Export des données
        # -------------------------
        st.subheader("📦 Exporter les données")

        col_csv, col_excel = st.columns(2)

        with col_csv:
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Télécharger en CSV",
                data=csv,
                file_name="donnees_meteo_pollution.csv",
                mime="text/csv"
            )

        with col_excel:
            excel_buffer = pd.ExcelWriter("export.xlsx", engine="xlsxwriter")
            df.to_excel(excel_buffer, index=False, sheet_name="Données")
            excel_buffer.close()

            with open("export.xlsx", "rb") as f:
                st.download_button(
                    label="Télécharger en Excel",
                    data=f,
                    file_name="donnees_meteo_pollution.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

    else:
        st.error("Impossible de récupérer les données depuis l'API.")
except Exception as e:
    st.error(f"Erreur lors de la connexion à l'API : {e}")

# -------------------------
# 📊 KPI PM2.5
# -------------------------
st.subheader("📊 KPI PM2.5")

try:
    response = requests.get(f"{API_URL}/kpi")
    if response.status_code == 200:
        kpi = response.json()
        st.metric("PM2.5 moyen", round(kpi.get("pm2_5_avg", 0), 2))
    else:
        st.error("Impossible de récupérer le KPI.")
except Exception as e:
    st.error(f"Erreur lors de la connexion à l'API : {e}")


# -------------------------
# 🟡 Dernier KPI Gold
# -------------------------
st.subheader("🟡 Dernier KPI Gold (Agrégation journalière)")

try:
    latest_kpi = requests.get(f"{API_URL}/gold/kpi/latest").json()
    st.json(latest_kpi)
except Exception as e:
    st.error(f"Erreur lors de la récupération du dernier KPI Gold : {e}")

# -------------------------
# 📘 Résumé global Gold
# -------------------------
st.subheader("📘 Résumé global Gold (min / max / moyenne)")

try:
    summary = requests.get(f"{API_URL}/gold/kpi/summary").json()
    st.json(summary)
except Exception as e:
    st.error(f"Erreur lors de la récupération du résumé Gold : {e}")

# -------------------------
# 📈 Série journalière Gold
# -------------------------
st.subheader("📈 Évolution journalière PM2.5 / PM10 (Gold)")

try:
    gold_data = requests.get(f"{API_URL}/gold/kpi").json()
    df_gold = pd.DataFrame(gold_data)

    if not df_gold.empty:
        df_gold["date"] = pd.to_datetime(df_gold["date"])
        df_gold = df_gold.sort_values("date").set_index("date")

        st.line_chart(df_gold[["pm2_5", "pm10"]])
    else:
        st.warning("Aucune donnée Gold disponible.")
except Exception as e:
    st.error(f"Erreur lors de l'affichage des KPI Gold : {e}")


# -------------------------
# 🤖 Prédiction PM2.5
# -------------------------
st.subheader("🤖 Prédiction PM2.5 (IA simple)")

try:
    pred = requests.get(f"{API_URL}/predict").json()

    if "prediction_pm25_next_hour" in pred:
        st.metric(
            "PM2.5 prévu dans 1h",
            pred["prediction_pm25_next_hour"],
            delta=pred["prediction_pm25_next_hour"] - pred["current_pm25"]
        )
    else:
        st.warning("Impossible de calculer la prédiction.")

except Exception as e:
    st.error(f"Erreur lors de la prédiction : {e}")


# -------------------------
# 🔮 Projection PM2.5 sur 6h
# -------------------------
st.subheader("🔮 Projection PM2.5 sur les 6 prochaines heures")

try:
    pred_multi = requests.get(f"{API_URL}/predict_multi").json()

    if "predictions" in pred_multi:
        df_pred = pd.DataFrame(pred_multi["predictions"])
        df_pred["time"] = pd.to_datetime(df["time"].max()) + pd.to_timedelta(df_pred["hour_offset"], unit="h")

        fig_pred = px.line(
            df_pred,
            x="time",
            y="predicted_pm25",
            title="Prévision PM2.5 sur les 6 prochaines heures",
            markers=True
        )
        st.plotly_chart(fig_pred)
    else:
        st.warning("Impossible de calculer les prédictions multi‑heures.")

except Exception as e:
    st.error(f"Erreur lors de la prédiction multi‑heures : {e}")



# -------------------------
# 📍 Dernière mesure
# -------------------------
st.subheader("📍 Dernière mesure disponible")

try:
    latest = requests.get(f"{API_URL}/latest").json()
    st.json(latest)
except Exception as e:
    st.error(f"Erreur lors de la récupération de la dernière mesure : {e}")

# -------------------------
# 📊 Statistiques globales
# -------------------------
st.subheader("📊 Statistiques globales")

try:
    stats = requests.get(f"{API_URL}/stats").json()

    colA, colB = st.columns(2)

    with colA:
        st.metric("PM2.5 min", stats["pm2_5"]["min"])
        st.metric("PM2.5 max", stats["pm2_5"]["max"])
        st.metric("PM2.5 moyen", round(stats["pm2_5"]["avg"], 2))

    with colB:
        st.metric("PM10 min", stats["pm10"]["min"])
        st.metric("PM10 max", stats["pm10"]["max"])
        st.metric("PM10 moyen", round(stats["pm10"]["avg"], 2))

except Exception as e:
    st.error(f"Erreur lors de la récupération des statistiques : {e}")

# -------------------------
# 📅 Filtrer par dates
# -------------------------
st.subheader("📅 Filtrer les données par dates")

start = st.date_input("Date de début")
end = st.date_input("Date de fin")

if st.button("Filtrer"):
    try:
        url = f"{API_URL}/range?start={start}&end={end}"
        filtered = requests.get(url).json()
        df_filtered = pd.DataFrame(filtered)

        if df_filtered.empty:
            st.warning("Aucune donnée pour cette période.")
        else:
            st.dataframe(df_filtered)
    except Exception as e:
        st.error(f"Erreur lors du filtrage : {e}")

# -------------------------
# 📈 Graphiques interactifs
# -------------------------
if df is not None:

    # 🎛️ Sélecteur de polluant
    st.subheader("🎛️ Choisir un polluant à afficher")

    polluant = st.selectbox(
        "Polluant",
        options=["pm2_5", "pm10"],
        format_func=lambda x: "PM2.5" if x == "pm2_5" else "PM10"
    )

    # 🎛️ Sélecteur météo
    st.subheader("🎛️ Choisir une variable météo")

    meteo_var = st.selectbox(
        "Variable météo",
        options=["temperature_2m", "relativehumidity_2m"],
        format_func=lambda x: "Température (°C)" if x == "temperature_2m" else "Humidité (%)"
    )

    # 📈 Graphique dynamique du polluant
    st.subheader(f"📈 Évolution de { 'PM2.5' if polluant=='pm2_5' else 'PM10' }")
    st.line_chart(df.set_index("time")[polluant])

    # 🌡️ Graphique météo dynamique
    st.subheader(f"🌡️ Évolution de { 'la température (°C)' if meteo_var=='temperature_2m' else 'l’humidité (%)' }")
    st.line_chart(df.set_index("time")[meteo_var])

    # -------------------------
    # 📊 Graphique combiné
    # -------------------------
    st.subheader("📊 Polluant + Météo (graphique combiné)")

    fig_combo = px.line(
        df,
        x="time",
        y=[polluant, meteo_var],
        labels={"value": "Valeur", "variable": "Mesure"},
        title="Évolution combinée : Polluant et Variable Météo"
    )
    st.plotly_chart(fig_combo)

    # -------------------------
    # 🔬 Corrélations
    # -------------------------
    st.subheader("🔬 Corrélations")

    fig1 = px.scatter(
        df, x=meteo_var, y=polluant, trendline="ols",
        title=f"{ 'Température (°C)' if meteo_var=='temperature_2m' else 'Humidité (%)' } vs { 'PM2.5' if polluant=='pm2_5' else 'PM10' }"
    )
    st.plotly_chart(fig1)


# ------------------------- # 🗺️ Carte géographique # -------------------------
st.subheader("🗺️ Carte des stations")
try:
    map_data = requests.get(f"{API_URL}/map").json()
    df_map = pd.DataFrame(map_data)
    if not df_map.empty:
        st.map(df_map.rename(columns={"lat": "latitude", "lon": "longitude"}))
    else:
        st.warning("Aucune donnée géographique disponible.")
except Exception as e:
    st.error(f"Erreur lors de l'affichage de la carte : {e}")