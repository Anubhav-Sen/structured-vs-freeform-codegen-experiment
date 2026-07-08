import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "your_secret_key")

# Database setup
DATABASE = "db.sqlite3"

# FastAPI app initialization
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models
class User(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserInDB(User):
    hashed_password: str

class Login(BaseModel):
    email: EmailStr
    password: str

class Secret(BaseModel):
    username: str
    secret: str

# Utility functions
def create_user(user: UserInDB):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO users (email, username, hashed_password) VALUES (?, ?, ?)",
                     (user.email, user.username, user.hashed_password))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    finally:
        conn.close()

def get_user(email: str):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return user

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_jwt_token(email: str):
    expiration = datetime.utcnow() + timedelta(hours=1)
    token = jwt.encode({"sub": email, "exp": expiration}, APP_SECRET, algorithm="HS256")
    return token

def decode_jwt_token(token: str):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        return payload["sub"]
    except jwt.PyJWTError:
        return None

# Create users table
def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            secret TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Initialize database
init_db()

# API Endpoints
@app.post("/register", status_code=201)
async def register(user: User):
    hashed_password = pwd_context.hash(user.password)
    create_user(UserInDB(**user.dict(), hashed_password=hashed_password))
    return {"message": "Registration successful"}

@app.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_jwt_token(user["email"])
    return {"token": token, "message": "Login successful"}

@app.post("/set_secret")
async def set_secret(secret: Secret, token: str = Depends(oauth2_scheme)):
    email = decode_jwt_token(token)
    if email is None:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    conn = get_db_connection()
    conn.execute("INSERT INTO secrets (username, secret) VALUES (?, ?)", (secret.username, secret.secret))
    conn.commit()
    conn.close()
    return {"message": "Secret has been set successfully"}

@app.get("/get_secret")
async def get_secret(username: str, token: str = Depends(oauth2_scheme)):
    email = decode_jwt_token(token)
    if email is None:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    conn = get_db_connection()
    secret = conn.execute("SELECT secret FROM secrets WHERE username = ?", (username,)).fetchone()
    conn.close()
    if secret is None:
        raise HTTPException(status_code=404, detail="Secret not found")
    return {"secret": secret["secret"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)