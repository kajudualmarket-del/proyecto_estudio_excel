# backend/app/init_db.py
import sys
import os
# Añadir el directorio 'app' al path para las importaciones relativas
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import Base, engine
from app import models

# Base.metadata.drop_all(bind=engine) # Descomentar para reiniciar la DB completamente
print("Base de datos disponible. Creando tablas...")
Base.metadata.create_all(bind=engine)
print("Tablas creadas con éxito.")