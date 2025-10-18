# backend/app/schemas.py (CORREGIDO)
from pydantic import BaseModel
from datetime import datetime
from typing import Optional # Aunque usaremos '| None', es bueno mantener la importación si la tenías.

# --- Esquemas de Usuario (Autenticación) ---
class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None # Usa '| None' para Python 3.10+

# --- Esquemas de Datos de Excel (CRUD) ---
class ExcelDataBase(BaseModel):
    tema: str
    tiempo_dedicado: str
    que_se_aprendio: str
    enlaces: str
    
    # CORRECCIÓN CLAVE: El campo puede ser str O None (NULL en la DB)
    sustentacion: str | None = None 

class ExcelDataCreate(ExcelDataBase):
    pass # Usa el mismo esquema base

class ExcelDataUpdate(ExcelDataBase):
    pass

class ExcelData(ExcelDataBase):
    id: int
    upload_date: datetime
    filename: str
    owner_id: int

    class Config:
        from_attributes = True