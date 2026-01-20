from sqlalchemy import Column, Float, BigInteger, DateTime
from .database import Base

class MeteoPollution(Base):
    __tablename__ = "meteo_pollution"

    time = Column(DateTime, primary_key=True)

    # Météo
    temperature_2m = Column(Float)
    relativehumidity_2m = Column(BigInteger)

    # Pollution
    pm10 = Column(Float)
    pm2_5 = Column(Float)
    carbon_monoxide = Column(Float)
    nitrogen_dioxide = Column(Float)
    ozone = Column(Float)
    sulphur_dioxide = Column(Float)

    # Géolocalisation (nouveau)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
