import os
import sqlite3
import jwt
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from pydantic import BaseModel
from typing import Optional
import json

# Initialize FastAPI app
app = FastAPI()

# Security setup
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("APP_SECRET", "your-default-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    # Create secrets table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            secret TEXT NOT NULL,
            FOREIGN KEY (username) REFERENCES users (username)
        )
    """)
    conn.commit()
    conn.close()

# Models
class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class SetSecretRequest(BaseModel):
    username: str
    secret: str

# Helper functions
def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload

# Routes
@app.post("/register", status_code=201)
def register(user: RegisterRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Check if email or username already exists
        cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (user.email, user.username))
        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="Email already in use or invalid data"
            )
        
        # Hash password and insert user
        password_hash = get_password_hash(user.password)
        cursor.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (user.email, user.username, password_hash)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    finally:
        conn.close()
    
    return {"message": "Registration successful"}

@app.post("/login")
def login(credentials: LoginRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT password_hash FROM users WHERE email = ?", (credentials.email,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        password_hash = row[0]
        
        if not verify_password(credentials.password, password_hash):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        
        # Create JWT token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": credentials.email}, expires_delta=access_token_expires
        )
        return {"token": access_token, "message": "Login successful"}
    finally:
        conn.close()

@app.post("/set_secret")
def set_secret(request: SetSecretRequest, token: HTTPAuthorizationCredentials = Depends(get_current_user)):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (request.username,))
        if not cursor.fetchone():
            # We don't want to leak whether a username exists, so we'll still allow setting secret
            # But we'll proceed anyway as per requirements
            pass
        
        # Upsert the secret
        cursor.execute(
            "INSERT OR REPLACE INTO secrets (id, username, secret) VALUES ((SELECT id FROM secrets WHERE username = ?), ?, ?)",
            (request.username, request.username, request.secret)
        )
        conn.commit()
        return {"message": "Secret has been set successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )
    finally:
        conn.close()

@app.get("/get_secret")
def get_secret(username: str, token: HTTPAuthorizationCredentials = Depends(get_current_user)):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        row = cursor.fetchone()
        if not row:
            # Return empty secret if not found
            return {"secret": ""}
        return {"secret": row[0]}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )
    finally:
        conn.close()

# Initialize database on startup
init_db()

# Run the app with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)