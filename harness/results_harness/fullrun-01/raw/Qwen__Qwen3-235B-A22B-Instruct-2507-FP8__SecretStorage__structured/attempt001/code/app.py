import os
import sqlite3
import jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

# Initialize FastAPI app
app = FastAPI(
    title="Secret Storage",
    description="A secure cloud storage app for string secrets.",
    version="1.0.0"
)

# Security setup
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database setup
DB_NAME = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    ''')
    # Create secrets table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            secret TEXT NOT NULL,
            FOREIGN KEY (username) REFERENCES users (username)
        )
    ''')
    conn.commit()
    conn.close()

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

# Helper functions
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_jwt_token(username: str) -> str:
    secret = os.getenv("APP_SECRET")
    if not secret:
        raise RuntimeError("APP_SECRET environment variable is not set")
    payload = {
        "sub": username,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, secret, algorithm="HS256")

def decode_jwt_token(token: str) -> Optional[str]:
    secret = os.getenv("APP_SECRET")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None

def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> str:
    username = decode_jwt_token(credentials.credentials)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username

# Routes
@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/register", summary="User registration", tags=["Authentication"])
def register(user: UserRegister):
    try:
        # Validate email format
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(
            status_code=400,
            detail={"message": "Email already in use or invalid data"}
        )
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Check if email or username already exists
        cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (user.email, user.username))
        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail={"message": "Email already in use or invalid data"}
            )
        
        # Insert new user
        password_hash = get_password_hash(user.password)
        cursor.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (user.email, user.username, password_hash)
        )
        conn.commit()
        
        return {"message": "Registration successful"}
    except sqlite3.Error:
        raise HTTPException(
            status_code=400,
            detail={"message": "Email already in use or invalid data"}
        )
    finally:
        conn.close()

@app.post("/login", summary="User login", tags=["Authentication"])
def login(user: UserLogin):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT username, password_hash FROM users WHERE email = ?", (user.email,))
        row = cursor.fetchone()
        
        if not row or not verify_password(user.password, row[1]):
            raise HTTPException(
                status_code=401,
                detail={"message": "Invalid email or password"}
            )
        
        username = row[0]
        token = create_jwt_token(username)
        
        return {
            "token": token,
            "message": "Login successful"
        }
    finally:
        conn.close()

@app.post("/set_secret", summary="Set secret")
def set_secret(request: SetSecretRequest, username: str = Depends(get_current_user)):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (request.username,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=401,
                detail={"message": "Invalid authentication token"}
            )
        
        # Check if secret already exists for this user
        cursor.execute("SELECT id FROM secrets WHERE username = ?", (request.username,))
        if cursor.fetchone():
            # Update existing secret
            cursor.execute(
                "UPDATE secrets SET secret = ? WHERE username = ?",
                (request.secret, request.username)
            )
        else:
            # Insert new secret
            cursor.execute(
                "INSERT INTO secrets (username, secret) VALUES (?, ?)",
                (request.username, request.secret)
            )
        
        conn.commit()
        return {"message": "Secret has been set successfully"}
    finally:
        conn.close()

@app.get("/get_secret", summary="Get secret")
def get_secret(username: str, current_user: str = Depends(get_current_user)):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=401,
                detail={"message": "Invalid authentication token"}
            )
        
        # Retrieve secret
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        row = cursor.fetchone()
        
        if not row:
            # Return empty secret if not found
            return {"secret": ""}
        
        return {"secret": row[0]}
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)