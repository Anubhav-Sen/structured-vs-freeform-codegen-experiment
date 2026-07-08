import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from dotenv import load_dotenv

load_dotenv()

# Load APP_SECRET from environment variables
APP_SECRET = os.getenv("APP_SECRET", "your_secret_key")

# Database setup
DATABASE = 'db.sqlite3'

# Create tables if they don't exist
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invitations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                invite_id TEXT UNIQUE NOT NULL
            )
        ''')
        conn.commit()

init_db()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# FastAPI app
app = FastAPI()

# Models
class InviteUserRequest(BaseModel):
    email: EmailStr

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

class InviteResponse(BaseModel):
    invite_id: str
    message: str

class UserResponse(BaseModel):
    message: str

# Helper functions
def create_invite_id():
    return os.urandom(16).hex()

def get_invitation(email: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT invite_id FROM invitations WHERE email = ?", (email,))
        return cursor.fetchone()

def save_invitation(email: str, invite_id: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO invitations (email, invite_id) VALUES (?, ?)", (email, invite_id))
        conn.commit()

def create_user(user_name: str, password: str):
    hashed_password = pwd_context.hash(password)
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (user_name, password) VALUES (?, ?)", (user_name, hashed_password))
        conn.commit()

def is_invite_valid(invite_id: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT email FROM invitations WHERE invite_id = ?", (invite_id,))
        return cursor.fetchone() is not None

# Routes
@app.post("/invite_user", response_model=InviteResponse)
async def invite_user(request: InviteUserRequest):
    email = request.email
    existing_invite = get_invitation(email)
    
    if existing_invite:
        invite_id = existing_invite[0]
        return InviteResponse(invite_id=invite_id, message="Invitation already exists.")
    
    invite_id = create_invite_id()
    save_invitation(email, invite_id)
    return InviteResponse(invite_id=invite_id, message="Invitation created successfully.")

@app.post("/create_user", response_model=UserResponse)
async def create_user_endpoint(request: CreateUserRequest):
    if not is_invite_valid(request.invite_id):
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    
    try:
        create_user(request.user_name, request.password)
        return UserResponse(message="User created successfully.")
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists. Try providing a different username.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)