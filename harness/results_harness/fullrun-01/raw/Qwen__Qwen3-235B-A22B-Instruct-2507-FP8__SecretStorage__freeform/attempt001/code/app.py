import os
import sqlite3
import jwt
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError
from typing import Optional

# Initialize FastAPI app
app = FastAPI()

# Security setup
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("APP_SECRET", "your-secret-key-change-in-production")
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
class UserRegister(BaseModel):
    email: str
    username: str
    password: str

class UserLogin(BaseModel):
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

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return username
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Routes
@app.post("/register", status_code=201)
async def register(user: UserRegister):
    # Validate email
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    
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
        
        # Hash password and store user
        password_hash = get_password_hash(user.password)
        cursor.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (user.email, user.username, password_hash)
        )
        conn.commit()
        
        return {"message": "Registration successful"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    finally:
        conn.close()

@app.post("/login")
async def login(user: UserLogin):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT username, password_hash FROM users WHERE email = ?", (user.email,))
        row = cursor.fetchone()
        
        if not row or not verify_password(user.password, row[1]):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        
        username = row[0]
        access_token = create_access_token(
            data={"sub": username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return {
            "token": access_token,
            "message": "Login successful"
        }
    finally:
        conn.close()

@app.post("/set_secret")
async def set_secret(request: SetSecretRequest, username: str = Depends(get_current_user)):
    # Verify that the authenticated user is setting their own secret
    if username != request.username:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (request.username,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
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
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )
    finally:
        conn.close()

@app.get("/get_secret")
async def get_secret(username: str, auth_username: str = Depends(get_current_user)):
    # Verify that the authenticated user is retrieving their own secret
    if auth_username != username:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )
        
        # Retrieve secret
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        row = cursor.fetchone()
        
        if not row:
            # Return empty secret if none exists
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
@app.on_event("startup")
def on_startup():
    init_db()

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)