# backend/app/models.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .db import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), unique=True, index=True, nullable=False) # OK: Usa username
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Integer, default=1) # 1: True, 0: False

    # Relación con los archivos subidos
    excel_data = relationship("ExcelData", back_populates="owner")

class ExcelData(Base):
    __tablename__ = "excel_data"

    id = Column(Integer, primary_key=True, index=True)
    # Columnas específicas del excel
    tema = Column(String(255), index=True)
    tiempo_dedicado = Column(String(255))
    que_se_aprendio = Column(Text)
    enlaces = Column(Text)
    sustentacion = Column(String(255))
    
    # Metadatos
    upload_date = Column(DateTime, default=datetime.now)
    filename = Column(String(255))
    
    # Campo para el usuario que subió el archivo (Relación)
    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="excel_data")