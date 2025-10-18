# backend/app/utils.py (CORREGIDO)
from passlib.context import CryptContext
import pandas as pd
import numpy as np  # <-- NUEVA IMPORTACIÓN
from typing import IO

# Hashing de Contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Lector de Excel
def read_excel_file(file: IO) -> list[dict]:
    """Lee el archivo Excel y devuelve una lista de diccionarios."""
    try:
        df = pd.read_excel(file, engine='openpyxl')
        
        # Renombrar columnas para que coincidan con el modelo (si es necesario)
        # Esto es necesario si los nombres en el Excel no coinciden con los del modelo de BD
        df.columns = [
            'tema', 'tiempo_dedicado', 'que_se_aprendio', 
            'enlaces', 'sustentacion'
        ]
        
        # Eliminar filas con todos los valores nulos
        df.dropna(how='all', inplace=True)
        
        # ==========================================================
        # 🟢 CORRECCIÓN CLAVE para el error "nan can not be used with MySQL"
        # Reemplaza todas las instancias de NaN (pandas/numpy) por None (Python/SQL)
        df = df.replace({np.nan: None})
        # ==========================================================
        
        # Convertir a lista de diccionarios
        return df.to_dict('records')

    except Exception as e:
        print(f"Error al leer el archivo Excel: {e}")
        # En una aplicación real, se manejaría un error más específico.
        raise ValueError("Error al procesar el contenido del archivo Excel. Asegúrese del formato de las columnas.")