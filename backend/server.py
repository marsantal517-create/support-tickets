from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import xlsxwriter

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection with error handling
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'polylico_tickets')

client = None
db = None

def get_db():
    global client, db
    if client is None:
        client = AsyncIOMotorClient(mongo_url)
        db = client[db_name]
    return db

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET', 'polylico-secret-key-2024')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

app = FastAPI(title="Sistema de Tickets Polylico")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Constants
DEPARTMENTS = [
    "RH", "Contabilidad", "Compras", "Ventas", "Sistemas", "Marketing",
    "Operaciones", "Calidad", "Planta", "Almacén", "Extrusión",
    "Inteligencia Comercial", "Dirección"
]

TICKET_STATUSES = ["Nuevo", "En Proceso", "Pendiente", "Resuelto", "Cerrado"]

CATEGORIES = {
    "Incidencia": "Alta",
    "Solicitud de servicio": "Media",
    "Incidencia crítica": "Crítica",
    "Solicitud de acceso": "Media",
    "Cambio": "Media",
    "Problema": "Alta",
    "Alta / Baja / Movimiento": "Baja",
    "Mantenimiento preventivo": "Baja",
    "Otro": "Alta"
}

PRIORITIES = ["Crítica", "Alta", "Media", "Baja"]

# Pydantic Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    department: str
    is_admin: bool = False

class UserUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    is_admin: Optional[bool] = None
    is_active: Optional[bool] = None

class UserPasswordUpdate(BaseModel):
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    department: str
    is_admin: bool
    is_active: bool
    created_at: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    token: str
    user: UserResponse

class TicketCreate(BaseModel):
    title: str
    category: str
    description: str
    assigned_to: Optional[str] = None

class TicketUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    priority: Optional[str] = None

class CommentCreate(BaseModel):
    content: str

class TicketResponse(BaseModel):
    id: str
    ticket_number: str
    title: str
    category: str
    priority: str
    status: str
    description: str
    created_by: dict
    assigned_to: Optional[dict] = None
    created_at: str
    updated_at: str
    comments: List[dict] = []
    history: List[dict] = []

class StatsResponse(BaseModel):
    total_tickets: int
    by_status: dict
    by_priority: dict
    by_department: dict
    recent_tickets: List[dict]

# Helper Functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, email: str, is_admin: bool) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "is_admin": is_admin,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    database = get_db()
    user = await database.users.find_one({"id": payload["user_id"]}, {"_id": 0})
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=401, detail="Usuario no autorizado")
    return user

async def get_admin_user(user: dict = Depends(get_current_user)):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Acceso denegado. Se requieren permisos de administrador")
    return user

def is_sistemas_user(user: dict) -> bool:
    """Check if user belongs to Sistemas department or is admin"""
    return user.get("department") == "Sistemas" or user.get("is_admin", False)

async def get_sistemas_user(user: dict = Depends(get_current_user)):
    """Only allow Sistemas department users to perform ticket management actions"""
    if not is_sistemas_user(user):
        raise HTTPException(status_code=403, detail="Solo el departamento de Sistemas puede gestionar tickets")
    return user

def get_priority_from_category(category: str) -> str:
    return CATEGORIES.get(category, "Media")

async def generate_ticket_number() -> str:
    database = get_db()
    count = await database.tickets.count_documents({})
    return f"TKT-{str(count + 1).zfill(6)}"

async def add_ticket_history(ticket_id: str, user: dict, action: str, details: str):
    database = get_db()
    history_entry = {
        "id": str(uuid.uuid4()),
        "action": action,
        "details": details,
        "user_id": user["id"],
        "user_name": user["name"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await database.tickets.update_one(
        {"id": ticket_id},
        {"$push": {"history": history_entry}}
    )

# Initialize admin user
async def init_admin_user():
    try:
        database = get_db()
        admin_email = "sistemas@polylico.com"
        existing = await database.users.find_one({"email": admin_email})
        if not existing:
            admin_user = {
                "id": str(uuid.uuid4()),
                "email": admin_email,
                "password": hash_password("admin"),
                "name": "Administrador Sistemas",
                "department": "Sistemas",
                "is_admin": True,
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await database.users.insert_one(admin_user)
            logging.info("Usuario administrador creado: sistemas@polylico.com")
    except Exception as e:
        logging.error(f"Error initializing admin user: {e}")

# Initialize sample data
async def init_sample_data():
    try:
        database = get_db()
        # Check if data exists
        ticket_count = await database.tickets.count_documents({})
        if ticket_count > 0:
            return
        
        # Create phantom users
        phantom_users = [
            {"id": str(uuid.uuid4()), "email": "juan.perez@polylico.com", "name": "Juan Pérez", "department": "Producción", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "maria.garcia@polylico.com", "name": "María García", "department": "Ventas", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "carlos.lopez@polylico.com", "name": "Carlos López", "department": "Almacén", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "ana.martinez@polylico.com", "name": "Ana Martínez", "department": "RH", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "roberto.sanchez@polylico.com", "name": "Roberto Sánchez", "department": "Operaciones", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "laura.rodriguez@polylico.com", "name": "Laura Rodríguez", "department": "Calidad", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "miguel.hernandez@polylico.com", "name": "Miguel Hernández", "department": "Extrusión", "is_admin": False, "is_active": True},
            {"id": str(uuid.uuid4()), "email": "sofia.torres@polylico.com", "name": "Sofía Torres", "department": "Contabilidad", "is_admin": False, "is_active": True},
        ]
        
        for user in phantom_users:
            user["password"] = hash_password("password123")
            user["created_at"] = datetime.now(timezone.utc).isoformat()
            existing = await database.users.find_one({"email": user["email"]})
            if not existing:
                await database.users.insert_one(user)
        
        # Get admin user for assignments
        admin = await database.users.find_one({"email": "sistemas@polylico.com"}, {"_id": 0})
    
        # Create sample tickets
        sample_tickets = [
            {"title": "Computadora no enciende", "category": "Incidencia", "description": "Mi equipo de cómputo no enciende desde ayer, necesito soporte urgente.", "status": "Nuevo", "created_by_idx": 0},
            {"title": "Solicitud de nuevo equipo", "category": "Solicitud de servicio", "description": "Requiero un monitor adicional para mi estación de trabajo.", "status": "En Proceso", "created_by_idx": 1, "assigned": True},
            {"title": "Sistema ERP caído", "category": "Incidencia crítica", "description": "El sistema ERP no responde, toda la operación está detenida.", "status": "En Proceso", "created_by_idx": 2, "assigned": True},
            {"title": "Acceso a carpeta compartida", "category": "Solicitud de acceso", "description": "Necesito acceso a la carpeta de reportes de ventas.", "status": "Pendiente", "created_by_idx": 3},
            {"title": "Actualización de antivirus", "category": "Mantenimiento preventivo", "description": "Programar actualización de antivirus en todos los equipos.", "status": "Resuelto", "created_by_idx": 4, "assigned": True},
            {"title": "Cambio de contraseña", "category": "Cambio", "description": "Olvidé mi contraseña del correo corporativo.", "status": "Cerrado", "created_by_idx": 5, "assigned": True},
            {"title": "Impresora sin tóner", "category": "Problema", "description": "La impresora del área de calidad no imprime, posible falta de tóner.", "status": "Nuevo", "created_by_idx": 5},
            {"title": "Alta de nuevo empleado", "category": "Alta / Baja / Movimiento", "description": "Se requiere crear cuenta para nuevo empleado en el departamento de Ventas.", "status": "En Proceso", "created_by_idx": 3, "assigned": True},
            {"title": "Falla en red WiFi", "category": "Incidencia", "description": "La red WiFi en el área de producción está muy lenta.", "status": "Pendiente", "created_by_idx": 6},
            {"title": "Respaldo de información", "category": "Otro", "description": "Necesito respaldar información importante antes de formatear mi equipo.", "status": "Nuevo", "created_by_idx": 7},
        ]
        
        for i, ticket_data in enumerate(sample_tickets):
            creator = phantom_users[ticket_data["created_by_idx"]]
            ticket = {
                "id": str(uuid.uuid4()),
                "ticket_number": f"TKT-{str(i + 1).zfill(6)}",
                "title": ticket_data["title"],
                "category": ticket_data["category"],
                "priority": get_priority_from_category(ticket_data["category"]),
                "status": ticket_data["status"],
                "description": ticket_data["description"],
                "created_by": {"id": creator["id"], "name": creator["name"], "email": creator["email"], "department": creator["department"]},
                "assigned_to": {"id": admin["id"], "name": admin["name"], "email": admin["email"], "department": admin["department"]} if ticket_data.get("assigned") and admin else None,
                "created_at": (datetime.now(timezone.utc) - timedelta(days=10-i, hours=i*2)).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "comments": [],
                "history": [
                    {
                        "id": str(uuid.uuid4()),
                        "action": "Ticket creado",
                        "details": f"Ticket creado por {creator['name']}",
                        "user_id": creator["id"],
                        "user_name": creator["name"],
                        "timestamp": (datetime.now(timezone.utc) - timedelta(days=10-i, hours=i*2)).isoformat()
                    }
                ]
            }
            await database.tickets.insert_one(ticket)
        
        logging.info("Datos de ejemplo creados")
    except Exception as e:
        logging.error(f"Error initializing sample data: {e}")

# Auth Routes
@api_router.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    database = get_db()
    user = await database.users.find_one({"email": request.email}, {"_id": 0})
    if not user or not verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    if not user.get("is_active", True):
        raise HTTPException(status_code=401, detail="Usuario desactivado")
    
    token = create_token(user["id"], user["email"], user["is_admin"])
    return LoginResponse(
        token=token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            department=user["department"],
            is_admin=user["is_admin"],
            is_active=user["is_active"],
            created_at=user["created_at"]
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        department=user["department"],
        is_admin=user["is_admin"],
        is_active=user["is_active"],
        created_at=user["created_at"]
    )

# User Management Routes (Admin only)
@api_router.post("/users", response_model=UserResponse)
async def create_user(user_data: UserCreate, admin: dict = Depends(get_admin_user)):
    database = get_db()
    existing = await database.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    if not user_data.email.endswith("@polylico.com"):
        raise HTTPException(status_code=400, detail="Solo se permiten correos @polylico.com")
    
    new_user = {
        "id": str(uuid.uuid4()),
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "department": user_data.department,
        "is_admin": user_data.is_admin,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await database.users.insert_one(new_user)
    return UserResponse(**{k: v for k, v in new_user.items() if k != "password"})

@api_router.get("/users", response_model=List[UserResponse])
async def get_users(
    admin: dict = Depends(get_admin_user),
    skip: int = 0,
    limit: int = 50
):
    database = get_db()
    limit = min(limit, 100)  # Cap at 100
    users = await database.users.find({}, {"_id": 0, "password": 0}).skip(skip).limit(limit).to_list(limit)
    return [UserResponse(**u) for u in users]

@api_router.get("/users/active", response_model=List[UserResponse])
async def get_active_users(
    user: dict = Depends(get_current_user),
    skip: int = 0,
    limit: int = 50
):
    database = get_db()
    limit = min(limit, 100)  # Cap at 100
    users = await database.users.find({"is_active": True}, {"_id": 0, "password": 0}).skip(skip).limit(limit).to_list(limit)
    return [UserResponse(**u) for u in users]

@api_router.get("/users/sistemas", response_model=List[UserResponse])
async def get_sistemas_users(user: dict = Depends(get_current_user)):
    """Get only users from Sistemas department for ticket assignment"""
    database = get_db()
    users = await database.users.find(
        {"is_active": True, "department": "Sistemas"}, 
        {"_id": 0, "password": 0}
    ).to_list(50)  # Sistemas dept won't have more than 50 users
    return [UserResponse(**u) for u in users]

@api_router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, admin: dict = Depends(get_admin_user)):
    database = get_db()
    user = await database.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return UserResponse(**user)

@api_router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, user_data: UserUpdate, admin: dict = Depends(get_admin_user)):
    database = get_db()
    update_dict = {k: v for k, v in user_data.model_dump().items() if v is not None}
    if not update_dict:
        raise HTTPException(status_code=400, detail="No hay datos para actualizar")
    
    result = await database.users.update_one({"id": user_id}, {"$set": update_dict})
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    user = await database.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    return UserResponse(**user)

@api_router.put("/users/{user_id}/password")
async def update_user_password(user_id: str, password_data: UserPasswordUpdate, admin: dict = Depends(get_admin_user)):
    database = get_db()
    hashed = hash_password(password_data.password)
    result = await database.users.update_one({"id": user_id}, {"$set": {"password": hashed}})
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"message": "Contraseña actualizada correctamente"}

@api_router.delete("/users/{user_id}")
async def delete_user(user_id: str, admin: dict = Depends(get_admin_user)):
    database = get_db()
    if admin["id"] == user_id:
        raise HTTPException(status_code=400, detail="No puedes eliminar tu propia cuenta")
    result = await database.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"message": "Usuario eliminado correctamente"}

# Ticket Routes
@api_router.post("/tickets", response_model=TicketResponse)
async def create_ticket(ticket_data: TicketCreate, user: dict = Depends(get_current_user)):
    database = get_db()
    ticket_number = await generate_ticket_number()
    priority = get_priority_from_category(ticket_data.category)
    
    assigned_to = None
    if ticket_data.assigned_to:
        assigned_user = await database.users.find_one({"id": ticket_data.assigned_to}, {"_id": 0, "password": 0})
        if assigned_user:
            assigned_to = {"id": assigned_user["id"], "name": assigned_user["name"], "email": assigned_user["email"], "department": assigned_user["department"]}
    
    ticket = {
        "id": str(uuid.uuid4()),
        "ticket_number": ticket_number,
        "title": ticket_data.title,
        "category": ticket_data.category,
        "priority": priority,
        "status": "Nuevo",
        "description": ticket_data.description,
        "created_by": {"id": user["id"], "name": user["name"], "email": user["email"], "department": user["department"]},
        "assigned_to": assigned_to,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "comments": [],
        "history": [
            {
                "id": str(uuid.uuid4()),
                "action": "Ticket creado",
                "details": f"Ticket creado por {user['name']}",
                "user_id": user["id"],
                "user_name": user["name"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        ]
    }
    
    await database.tickets.insert_one(ticket)
    ticket.pop("_id", None)
    return TicketResponse(**ticket)

@api_router.get("/tickets", response_model=List[TicketResponse])
async def get_tickets(
    status: Optional[str] = None,
    department: Optional[str] = None,
    priority: Optional[str] = None,
    search: Optional[str] = None,
    user_filter: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    query = {}
    
    # Non-admins can only see their own tickets or tickets assigned to them
    if not user.get("is_admin"):
        query["$or"] = [
            {"created_by.id": user["id"]},
            {"assigned_to.id": user["id"]}
        ]
    
    if status:
        query["status"] = status
    if department:
        query["created_by.department"] = department
    if priority:
        query["priority"] = priority
    if user_filter:
        if "$or" in query:
            # For non-admins, add user filter to existing conditions
            query["$and"] = [
                {"$or": query.pop("$or")},
                {"$or": [{"created_by.id": user_filter}, {"assigned_to.id": user_filter}]}
            ]
        else:
            query["$or"] = [{"created_by.id": user_filter}, {"assigned_to.id": user_filter}]
    if search:
        search_query = {"$or": [
            {"title": {"$regex": search, "$options": "i"}},
            {"ticket_number": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]}
        if query:
            query = {"$and": [query, search_query]}
        else:
            query = search_query
    
    tickets = await get_db().tickets.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return [TicketResponse(**t) for t in tickets]

@api_router.get("/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: str, user: dict = Depends(get_current_user)):
    database = get_db()
    ticket = await database.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    
    # Check access
    if not user.get("is_admin"):
        if ticket["created_by"]["id"] != user["id"] and (not ticket.get("assigned_to") or ticket["assigned_to"]["id"] != user["id"]):
            raise HTTPException(status_code=403, detail="No tienes acceso a este ticket")
    
    return TicketResponse(**ticket)

@api_router.put("/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(ticket_id: str, ticket_data: TicketUpdate, user: dict = Depends(get_current_user)):
    database = get_db()
    ticket = await database.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    
    # Check if user is from Sistemas or admin for management actions
    is_sistemas = is_sistemas_user(user)
    is_ticket_owner = ticket["created_by"]["id"] == user["id"]
    
    update_dict = {}
    history_entries = []
    
    # Title and description can be edited by owner or Sistemas
    if ticket_data.title and ticket_data.title != ticket["title"]:
        if not is_sistemas and not is_ticket_owner:
            raise HTTPException(status_code=403, detail="Solo puedes editar tus propios tickets")
        update_dict["title"] = ticket_data.title
        history_entries.append(f"Título cambiado de '{ticket['title']}' a '{ticket_data.title}'")
    
    if ticket_data.category and ticket_data.category != ticket["category"]:
        if not is_sistemas and not is_ticket_owner:
            raise HTTPException(status_code=403, detail="Solo puedes editar tus propios tickets")
        update_dict["category"] = ticket_data.category
        if not is_sistemas:
            update_dict["priority"] = get_priority_from_category(ticket_data.category)
        history_entries.append(f"Categoría cambiada de '{ticket['category']}' a '{ticket_data.category}'")
    
    # Priority can only be changed by Sistemas
    if ticket_data.priority and is_sistemas and ticket_data.priority != ticket["priority"]:
        update_dict["priority"] = ticket_data.priority
        history_entries.append(f"Prioridad cambiada de '{ticket['priority']}' a '{ticket_data.priority}'")
    
    if ticket_data.description and ticket_data.description != ticket["description"]:
        if not is_sistemas and not is_ticket_owner:
            raise HTTPException(status_code=403, detail="Solo puedes editar tus propios tickets")
        update_dict["description"] = ticket_data.description
        history_entries.append("Descripción actualizada")
    
    # Status can ONLY be changed by Sistemas
    if ticket_data.status and ticket_data.status != ticket["status"]:
        if not is_sistemas:
            raise HTTPException(status_code=403, detail="Solo el departamento de Sistemas puede cambiar el estado del ticket")
        update_dict["status"] = ticket_data.status
        history_entries.append(f"Estado cambiado de '{ticket['status']}' a '{ticket_data.status}'")
    
    # Assignment can ONLY be done by Sistemas
    if ticket_data.assigned_to is not None:
        if not is_sistemas:
            raise HTTPException(status_code=403, detail="Solo el departamento de Sistemas puede asignar tickets")
        if ticket_data.assigned_to == "":
            update_dict["assigned_to"] = None
            history_entries.append("Asignación removida")
        elif ticket_data.assigned_to != (ticket.get("assigned_to", {}) or {}).get("id"):
            assigned_user = await database.users.find_one({"id": ticket_data.assigned_to}, {"_id": 0, "password": 0})
            if assigned_user:
                # Only allow assignment to Sistemas users
                if assigned_user.get("department") != "Sistemas":
                    raise HTTPException(status_code=400, detail="Los tickets solo pueden asignarse a usuarios del departamento de Sistemas")
                update_dict["assigned_to"] = {"id": assigned_user["id"], "name": assigned_user["name"], "email": assigned_user["email"], "department": assigned_user["department"]}
                history_entries.append(f"Ticket asignado a {assigned_user['name']}")
    
    if update_dict:
        update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Add history entries
        for detail in history_entries:
            await add_ticket_history(ticket_id, user, "Actualización", detail)
        
        await database.tickets.update_one({"id": ticket_id}, {"$set": update_dict})
    
    updated_ticket = await database.tickets.find_one({"id": ticket_id}, {"_id": 0})
    return TicketResponse(**updated_ticket)

@api_router.post("/tickets/{ticket_id}/comments")
async def add_comment(ticket_id: str, comment_data: CommentCreate, user: dict = Depends(get_current_user)):
    database = get_db()
    ticket = await database.tickets.find_one({"id": ticket_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")
    
    comment = {
        "id": str(uuid.uuid4()),
        "content": comment_data.content,
        "user_id": user["id"],
        "user_name": user["name"],
        "user_department": user["department"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await database.tickets.update_one(
        {"id": ticket_id},
        {
            "$push": {"comments": comment},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    await add_ticket_history(ticket_id, user, "Comentario", f"Comentario agregado por {user['name']}")
    
    return comment

# Stats Routes
@api_router.get("/stats", response_model=StatsResponse)
async def get_stats(user: dict = Depends(get_current_user)):
    database = get_db()
    match_query = {}
    if not user.get("is_admin"):
        match_query["$or"] = [
            {"created_by.id": user["id"]},
            {"assigned_to.id": user["id"]}
        ]
    
    # Use aggregation pipeline for optimized single query
    pipeline = [
        {"$match": match_query} if match_query else {"$match": {}},
        {"$facet": {
            "total": [{"$count": "count"}],
            "by_status": [
                {"$group": {"_id": "$status", "count": {"$sum": 1}}}
            ],
            "by_priority": [
                {"$group": {"_id": "$priority", "count": {"$sum": 1}}}
            ],
            "by_department": [
                {"$group": {"_id": "$created_by.department", "count": {"$sum": 1}}}
            ],
            "recent": [
                {"$sort": {"created_at": -1}},
                {"$limit": 5},
                {"$project": {"_id": 0}}
            ]
        }}
    ]
    
    result = await database.tickets.aggregate(pipeline).to_list(1)
    
    if not result:
        return StatsResponse(
            total_tickets=0,
            by_status={s: 0 for s in TICKET_STATUSES},
            by_priority={p: 0 for p in PRIORITIES},
            by_department={d: 0 for d in DEPARTMENTS},
            recent_tickets=[]
        )
    
    data = result[0]
    
    # Process total
    total = data["total"][0]["count"] if data["total"] else 0
    
    # Process by_status
    by_status = {s: 0 for s in TICKET_STATUSES}
    for item in data["by_status"]:
        if item["_id"] in by_status:
            by_status[item["_id"]] = item["count"]
    
    # Process by_priority
    by_priority = {p: 0 for p in PRIORITIES}
    for item in data["by_priority"]:
        if item["_id"] in by_priority:
            by_priority[item["_id"]] = item["count"]
    
    # Process by_department
    by_department = {d: 0 for d in DEPARTMENTS}
    for item in data["by_department"]:
        if item["_id"] in by_department:
            by_department[item["_id"]] = item["count"]
    
    return StatsResponse(
        total_tickets=total,
        by_status=by_status,
        by_priority=by_priority,
        by_department=by_department,
        recent_tickets=data["recent"]
    )

# Constants endpoints
@api_router.get("/constants/departments")
async def get_departments():
    return {"departments": DEPARTMENTS}

@api_router.get("/constants/statuses")
async def get_statuses():
    return {"statuses": TICKET_STATUSES}

@api_router.get("/constants/categories")
async def get_categories():
    return {"categories": CATEGORIES}

@api_router.get("/constants/priorities")
async def get_priorities():
    return {"priorities": PRIORITIES}

# Export Routes
@api_router.get("/export/tickets/excel")
async def export_tickets_excel(
    status: Optional[str] = None,
    department: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    database = get_db()
    query = {}
    if not user.get("is_admin"):
        query["$or"] = [{"created_by.id": user["id"]}, {"assigned_to.id": user["id"]}]
    if status:
        query["status"] = status
    if department:
        query["created_by.department"] = department
    
    tickets = await database.tickets.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet("Tickets")
    
    # Headers
    headers = ["No. Ticket", "Título", "Categoría", "Prioridad", "Estado", "Creado por", "Departamento", "Asignado a", "Fecha creación"]
    header_format = workbook.add_format({'bold': True, 'bg_color': '#0F67B1', 'font_color': 'white'})
    
    for col, header in enumerate(headers):
        worksheet.write(0, col, header, header_format)
    
    # Data
    for row, ticket in enumerate(tickets, 1):
        worksheet.write(row, 0, ticket["ticket_number"])
        worksheet.write(row, 1, ticket["title"])
        worksheet.write(row, 2, ticket["category"])
        worksheet.write(row, 3, ticket["priority"])
        worksheet.write(row, 4, ticket["status"])
        worksheet.write(row, 5, ticket["created_by"]["name"])
        worksheet.write(row, 6, ticket["created_by"]["department"])
        worksheet.write(row, 7, ticket.get("assigned_to", {}).get("name", "Sin asignar") if ticket.get("assigned_to") else "Sin asignar")
        worksheet.write(row, 8, ticket["created_at"][:10])
    
    # Adjust column widths
    worksheet.set_column(0, 0, 15)
    worksheet.set_column(1, 1, 40)
    worksheet.set_column(2, 8, 20)
    
    workbook.close()
    output.seek(0)
    
    return Response(
        content=output.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=tickets_polylico.xlsx"}
    )

@api_router.get("/export/tickets/pdf")
async def export_tickets_pdf(
    status: Optional[str] = None,
    department: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    database = get_db()
    query = {}
    if not user.get("is_admin"):
        query["$or"] = [{"created_by.id": user["id"]}, {"assigned_to.id": user["id"]}]
    if status:
        query["status"] = status
    if department:
        query["created_by.department"] = department
    
    tickets = await database.tickets.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title = Paragraph("Reporte de Tickets - Polylico", styles['Heading1'])
    elements.append(title)
    elements.append(Spacer(1, 20))
    
    # Table data
    data = [["No. Ticket", "Título", "Categoría", "Prioridad", "Estado", "Creado por", "Asignado a"]]
    for ticket in tickets:
        data.append([
            ticket["ticket_number"],
            ticket["title"][:30] + "..." if len(ticket["title"]) > 30 else ticket["title"],
            ticket["category"],
            ticket["priority"],
            ticket["status"],
            ticket["created_by"]["name"],
            ticket.get("assigned_to", {}).get("name", "Sin asignar") if ticket.get("assigned_to") else "Sin asignar"
        ])
    
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F67B1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
    ]))
    elements.append(table)
    
    doc.build(elements)
    output.seek(0)
    
    return Response(
        content=output.read(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=tickets_polylico.pdf"}
    )

# Health check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    try:
        await init_admin_user()
        await init_sample_data()
        logger.info("Sistema de Tickets Polylico iniciado")
    except Exception as e:
        logger.error(f"Error during startup: {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    global client
    if client:
        client.close()
