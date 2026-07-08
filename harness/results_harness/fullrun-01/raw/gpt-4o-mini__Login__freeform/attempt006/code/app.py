import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, constr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

# Database setup
DATABASE = "db.sqlite3"

# Create FastAPI instance
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# User model
class User(BaseModel):
    email: EmailStr
    password: constr(min_length=6)
    name: str

# Token model
class Token(BaseModel):
    token: str
    message: str

# Create database and users table
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                name TEXT NOT NULL
            )
        ''')
        conn.commit()

# Hash password
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

# Verify password
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# Create JWT token
def create_token(email: str) -> str:
    expiration = datetime.utcnow() + timedelta(hours=1)
    token = jwt.encode({"sub": email, "exp": expiration}, APP_SECRET, algorithm="HS256")
    return token

# Register endpoint
@app.post("/register", status_code=201)
async def register(user: User):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            hashed_password = hash_password(user.password)
            cursor.execute("INSERT INTO users (email, hashed_password, name) VALUES (?, ?, ?)",
                           (user.email, hashed_password, user.name))
            conn.commit()
            return {"message": "Registration successful"}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already in use or invalid data")

# Login endpoint
@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT hashed_password FROM users WHERE email = ?", (form_data.username,))
        user = cursor.fetchone()
        if user and verify_password(form_data.password, user[0]):
            token = create_token(form_data.username)
            return {"token": token, "message": "Login successful"}
        else:
            raise HTTPException(status_code=401, detail="Invalid email or password")

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)