# 🌦️ Dashboard Météo & Pollution — FastAPI • ETL • Streamlit • PostgreSQL • Docker

Ce projet propose une plateforme complète pour collecter, transformer, stocker et visualiser des données météo et pollution en temps réel.  
Il inclut :

- un **ETL automatisé** (Extraction → Transformation → Chargement)
- une **API FastAPI** exposant les données et les prédictions
- un **dashboard Streamlit** interactif
- une **base PostgreSQL** pour le stockage
- une **architecture Docker** entièrement reproductible

---

## 🚀 Fonctionnalités

### 🔄 ETL automatisé
- Récupération des données météo (Open‑Meteo)
- Récupération des données pollution
- Nettoyage et fusion des datasets
- Ajout automatique de la latitude/longitude de la station
- Chargement dans PostgreSQL
- Exécution automatique toutes les heures

### 🧩 API FastAPI
Endpoints disponibles :

| Endpoint | Description |
|---------|-------------|
| `/health` | Vérification du service |
| `/data` | Toutes les données |
| `/latest` | Dernière mesure |
| `/kpi` | Moyenne PM2.5 |
| `/stats` | Statistiques globales |
| `/range?start=...&end=...` | Filtrage par dates |
| `/predict` | Prédiction PM2.5 +1h |
| `/predict_multi` | Prédiction PM2.5 +6h |
| `/map` | Données géolocalisées pour la carte |

### 📊 Dashboard Streamlit
- Visualisation des séries temporelles
- KPI pollution
- Statistiques
- Export CSV/Excel
- Carte géographique
- Prédictions (+1h et +6h)

---

## 🏗️ Architecture

