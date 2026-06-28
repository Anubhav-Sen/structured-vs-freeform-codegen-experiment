import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from dotenv import load_dotenv

load_dotenv()

# Load APP_SECRET from environment variables
APP_SECRET = os.getenv("APP_SECRET")
if APP_SECRET is None:
    raise ValueError("APP_SECRET environment variable not set")

# Database setup
DATABASE = 'db.sqlite3'

# Create tables if they do not exist
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# FastAPI app
app = FastAPI()

# Pydantic models
class User(BaseModel):
    email: EmailStr
    password: str
    name: str

class Login(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    token: str
    message: str

# Helper functions
def create_user(email: str, password: str, name: str):
    hashed_password = pwd_context.hash(password)
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (email, password, name) VALUES (?, ?, ?)", (email, hashed_password, name))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already in use or invalid data")

def authenticate_user(email: str, password: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        if user and pwd_context.verify(password, user[0]):
            return True
        return False

def create_access_token(data: dict):
    return jwt.encode(data, APP_SECRET, algorithm=ALGORITHM)

# API endpoints
@app.post("/register", response_model=Token, status_code=201)
def register(user: User):
    create_user(user.email, user.password, user.name)
    return {"message": "Registration successful"}

@app.post("/login", response_model=Token)
def login(login: Login):
    if authenticate_user(login.email, login.password):
        token = create_access_token(data={"sub": login.email})
        return {"token": token, "message": "Login successful"}
    raise HTTPException(status_code=401, detail="Invalid email or password")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)