import os
import sqlite3
import jwt
import datetime
from passlib.context import CryptContext
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional

# Initialize FastAPI app
app = FastAPI(title="Secret Storage", description="A secure cloud storage app for string secrets.", version="1.0.0")

# Security scheme
security = HTTPBearer()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.getenv("APP_SECRET", "your-default-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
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

# Pydantic models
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

def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.datetime.utcnow() + expires_delta
    else:
        expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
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
@app.post("/register", status_code=201, summary="User registration", description="Register a new user with email, username and password.")
def register(user: UserRegister):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (user.email, user.username))
            if cursor.fetchone():
                raise HTTPException(
                    status_code=400,
                    detail="Email already in use or invalid data"
                )
            password_hash = get_password_hash(user.password)
            cursor.execute(
                "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
                (user.email, user.username, password_hash)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=400,
                detail="Email already in use or invalid data"
            )
    return {"message": "Registration successful"}

@app.post("/login", summary="User login", description="Authenticate a user with email and password.")
def login(user: UserLogin):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username, password_hash FROM users WHERE email = ?", (user.email,))
        row = cursor.fetchone()
        if not row or not verify_password(user.password, row[1]):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        username = row[0]
        access_token_expires = datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": username}, expires_delta=access_token_expires
        )
        return {"token": access_token, "message": "Login successful"}

@app.post("/set_secret", summary="Set secret", description="Save a secret on the server using the username, token, and the secret text.")
def set_secret(request: SetSecretRequest, token: HTTPAuthorizationCredentials = Depends(security)):
    username = get_current_user(token)
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (request.username,))
        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )
        # Upsert the secret
        cursor.execute(
            "INSERT OR REPLACE INTO secrets (username, secret) VALUES (?, ?)",
            (request.username, request.secret)
        )
        conn.commit()
    return {"message": "Secret has been set successfully"}

@app.get("/get_secret", summary="Get secret", description="Retrieve a secret based on the provided username.")
def get_secret(username: str, token: HTTPAuthorizationCredentials = Depends(security)):
    get_current_user(token)  # Authenticate
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        row = cursor.fetchone()
        if row is None:
            # Return empty secret if not found
            return {"secret": ""}
        return {"secret": row[0]}

# Initialize database on startup
init_db()

# Run the app with uvicorn if executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)