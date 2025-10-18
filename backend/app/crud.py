# backend/app/crud.py
from sqlalchemy.orm import Session
from . import models, schemas, utils
from fastapi import HTTPException
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError

# Configuración JWT (Secret y Algoritmo)
# CORRECCIÓN: Se eliminó el carácter invisible U+00A0 de esta línea.
SECRET_KEY = "your-super-secret-key"  # ¡CÁMBIALA EN PRODUCCIÓN!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# --- Lógica de Autenticación (JWT) ---
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user_from_token(db: Session, token: str):
    credentials_exception = HTTPException(
        status_code=401,
        detail="No se pudo validar la credencial",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = schemas.TokenData(username=username)
    except JWTError:
        raise credentials_exception
    
    user = db.query(models.User).filter(models.User.username == token_data.username).first()
    if user is None:
        raise credentials_exception
    return user

# --- Lógica CRUD para Usuarios ---
def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate):
    # Verificación de existencia (por si acaso)
    if get_user_by_username(db, user.username):
        raise HTTPException(status_code=400, detail="El nombre de usuario ya está registrado.")
        
    hashed_password = utils.get_password_hash(user.password)
    db_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# --- Lógica CRUD para Datos de Excel ---

def create_excel_data(db: Session, data_records: list[dict], filename: str, owner_id: int):
    new_data_objects = []
    for record in data_records:
        # Crea el objeto con los datos específicos y los metadatos
        db_data = models.ExcelData(
            owner_id=owner_id,
            filename=filename,
            tema=record.get('tema', 'N/A'),
            tiempo_dedicado=record.get('tiempo_dedicado', 'N/A'),
            que_se_aprendio=record.get('que_se_aprendio', 'N/A'),
            enlaces=record.get('enlaces', 'N/A'),
            sustentacion=record.get('sustentacion', 'N/A'),
        )
        new_data_objects.append(db_data)
        db.add(db_data)
        
    db.commit()
    return len(new_data_objects)

def get_excel_data_by_user(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    return db.query(models.ExcelData).filter(models.ExcelData.owner_id == user_id).offset(skip).limit(limit).all()

def get_excel_data_item(db: Session, data_id: int):
    return db.query(models.ExcelData).filter(models.ExcelData.id == data_id).first()

def update_excel_data_item(db: Session, item_id: int, item: schemas.ExcelDataUpdate):
    db_item = get_excel_data_item(db, item_id)
    if not db_item:
        return None
    
    # Actualiza los campos
    for field, value in item.model_dump(exclude_unset=True).items():
        setattr(db_item, field, value)
    
    db.commit()
    db.refresh(db_item)
    return db_item

def delete_excel_data_item(db: Session, item_id: int):
    db_item = get_excel_data_item(db, item_id)
    if db_item:
        db.delete(db_item)
        db.commit()
        return True
    return False