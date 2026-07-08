import os
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import jwt, JWTError

# Configuration
DATABASE_PATH = "db.sqlite3"
APP_SECRET = os.getenv("APP_SECRET", "default_secret_key_change_in_production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Models
class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class SetSecretRequest(BaseModel):
    username: str
    secret: str

# Initialize FastAPI app
app = FastAPI(
    title="Secret Storage",
    description="A secure cloud storage app for string secrets.",
    version="1.0.0"
)

# Initialize database
def init_db():
    with sqlite3.connect(DATABASE_PATH) as conn:
        cursor = conn.cursor()
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        # Secrets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS secrets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                secret TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (username) REFERENCES users (username)
            )
        """)
        conn.commit()

# Utility functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, APP_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, APP_SECRET, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        return username
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

# Routes
@app.post("/register", summary="User registration", tags=["Authentication"])
def register(user: UserRegister = Body(..., examples={
    "newUser": {
        "summary": "Sample new user",
        "value": {
            "email": "newuser@example.com",
            "username": "user1",
            "password": "newUserPassword"
        }
    }
})):
    try:
        with sqlite3.connect(DATABASE_PATH) as conn:
            cursor = conn.cursor()
            # Check if email or username already exists
            cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (user.email, user.username))
            if cursor.fetchone():
                raise HTTPException(status_code=400, detail="Email already in use or invalid data")
            
            # Hash password and insert user
            password_hash = hash_password(user.password)
            cursor.execute(
                "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
                (user.email, user.username, password_hash)
            )
            conn.commit()
            return {"message": "Registration successful"}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")

@app.post("/login", summary="User login", tags=["Authentication"])
def login(user: UserLogin = Body(..., examples={
    "user1": {
        "summary": "Sample user #1",
        "value": {
            "email": "user1@example.com",
            "password": "pass1"
        }
    }
})):
    with sqlite3.connect(DATABASE_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username, password_hash FROM users WHERE email = ?", (user.email,))
        row = cursor.fetchone()
        
        if row is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        username, password_hash = row
        if not verify_password(user.password, password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        access_token = create_access_token(
            data={"sub": username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return {"token": access_token, "message": "Login successful"}

@app.post("/set_secret", summary="Set secret")
def set_secret(request: SetSecretRequest = Body(..., examples={
    "example1": {
        "summary": "Set a secret for user1",
        "value": {
            "username": "user1",
            "secret": "mySecret"
        }
    }
}), current_user: str = Depends(get_current_user)):
    if request.username != current_user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    with sqlite3.connect(DATABASE_PATH) as conn:
        cursor = conn.cursor()
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (request.username,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        
        # Upsert the secret
        cursor.execute("""
            INSERT INTO secrets (username, secret, created_at, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(username) DO UPDATE SET secret=excluded.secret, updated_at=CURRENT_TIMESTAMP
        """, (request.username, request.secret))
        conn.commit()
    
    return {"message": "Secret has been set successfully"}

@app.get("/get_secret", summary="Get secret")
def get_secret(
    username: str,
    current_user: str = Depends(get_current_user)
):
    if username != current_user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    with sqlite3.connect(DATABASE_PATH) as conn:
        cursor = conn.cursor()
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        row = cursor.fetchone()
        
        if row is None:
            return {"secret": ""}  # Return empty secret if not set
        
        return {"secret": row[0]}

# Initialize database on startup
init_db()

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)