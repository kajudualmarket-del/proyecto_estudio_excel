# backend/app/main.py (CORREGIDO y Optimizado)
import time
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os 
from datetime import timedelta
import io

from . import crud, models, schemas, utils
from .db import engine, get_db

# CORRECCIÓN CLAVE: Agrega root_path="/api" para manejar el proxy de Nginx
app = FastAPI(
    title="API Proyecto Estudio - Excel & Auth",
    root_path="/api" 
)

# Configuración CORS
origins = [
    f"http://localhost:{os.getenv('FRONTEND_PORT', '8082')}",
    "http://localhost:8082",
    "*" # Permite todos temporalmente para desarrollo, ajusta esto!
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuración de seguridad
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)):
    """Dependencia para obtener el usuario autenticado a partir del token JWT."""
    user = crud.get_current_user_from_token(db, token)
    return user

# --- ENDPOINTS DE AUTENTICACIÓN ---

@app.post("/register", response_model=schemas.User)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Endpoint para registrar un nuevo usuario."""
    db_user = crud.get_user_by_username(db, username=user.username) 
    if db_user:
        raise HTTPException(status_code=400, detail="El nombre de usuario ya está registrado.")
    
    return crud.create_user(db=db, user=user)

@app.post("/token", response_model=schemas.Token)
def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session = Depends(get_db)):
    """Endpoint para iniciar sesión y obtener un token JWT."""
    user = crud.get_user_by_username(db, username=form_data.username) 
    
    if not user or not utils.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=crud.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = crud.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me/", response_model=schemas.User)
def read_users_me(current_user: Annotated[models.User, Depends(get_current_user)]):
    """Obtiene la información del usuario actualmente logueado."""
    return current_user

# --- ENDPOINT DE CARGA DE EXCEL ---

def simulate_progress(total_rows: int):
    """Simula un proceso de progreso en tiempo real."""
    if total_rows == 0:
        yield 100
        return
        
    steps = min(total_rows, 50) 
    
    for i in range(1, steps + 1):
        progress = int((i / steps) * 100)
        yield progress
        time.sleep(0.05)

@app.post("/upload/excel")
def upload_excel(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db),
    current_user: Annotated[models.User, Depends(get_current_user)] = None
):
    """
    Endpoint para subir y procesar el archivo Excel.
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=400,
            detail="Tipo de archivo no válido. Por favor sube un archivo .xlsx o .xls."
        )

    try:
        # 1. Leer y validar los datos del Excel
        file_content = file.file.read()
        # Ahora utils.read_excel_file() se encarga de convertir nan a None.
        records = utils.read_excel_file(io.BytesIO(file_content)) 
        
        total_rows = len(records)
        inserted_rows = crud.create_excel_data(db, records, file.filename, current_user.id)

        # 2. Simulación de progreso
        for progress in simulate_progress(total_rows):
            pass 
        
        return {
            "message": f"ÉXITO: Carga de Excel completada. {inserted_rows} filas insertadas.",
            "total_rows": total_rows,
            "user_id": current_user.id
        }

    except ValueError as e:
        # Esto captura el error lanzado por utils.read_excel_file si el formato es malo
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # 🟢 Mensaje de error mejorado. El log en la consola de Docker es la clave.
        print(f"Error al procesar el archivo: {e}") 
        raise HTTPException(status_code=500, detail="Error interno al procesar el archivo. Revisa los logs del backend para detalles.")

# --- ENDPOINTS CRUD DE DATOS DE EXCEL ---

@app.get("/data/", response_model=list[schemas.ExcelData])
def get_user_data(
    db: Session = Depends(get_db),
    current_user: Annotated[models.User, Depends(get_current_user)] = None
):
    """Obtiene todos los datos de Excel subidos por el usuario actual."""
    return crud.get_excel_data_by_user(db, current_user.id)

@app.put("/data/{item_id}", response_model=schemas.ExcelData)
def update_item(
    item_id: int, 
    item: schemas.ExcelDataUpdate, 
    db: Session = Depends(get_db),
    current_user: Annotated[models.User, Depends(get_current_user)] = None
):
    """Actualiza un registro específico del Excel, solo si pertenece al usuario."""
    db_item = crud.get_excel_data_item(db, item_id)
    
    if not db_item:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    if db_item.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
        
    return crud.update_excel_data_item(db, item_id, item)

@app.delete("/data/{item_id}")
def delete_item(
    item_id: int, 
    db: Session = Depends(get_db),
    current_user: Annotated[models.User, Depends(get_current_user)] = None
):
    """Elimina un registro específico del Excel, solo si pertenece al usuario."""
    db_item = crud.get_excel_data_item(db, item_id)

    if not db_item:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    if db_item.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
        
    if crud.delete_excel_data_item(db, item_id):
        return {"message": "Registro eliminado con éxito."}
    else:
        raise HTTPException(status_code=500, detail="Error al eliminar el registro.")

# Endpoint de Salud (No requiere autenticación)
@app.get("/")
def read_root():
    return {"message": "Servicio Backend de Proyecto Estudio operativo."}