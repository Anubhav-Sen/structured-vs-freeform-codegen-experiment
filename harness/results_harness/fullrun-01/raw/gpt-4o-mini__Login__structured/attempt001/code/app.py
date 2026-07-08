import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from dotenv import load_dotenv

load_dotenv()

DATABASE = 'db.sqlite3'
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database setup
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

# Models
class User(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserInDB(User):
    hashed_password: str

class Token(BaseModel):
    token: str
    message: str

class Message(BaseModel):
    message: str

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_jwt_token(email: str):
    return jwt.encode({"sub": email}, APP_SECRET, algorithm="HS256")

def get_user(db, email: str):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    if user:
        return UserInDB(email=user[1], hashed_password=user[2], name=user[3])
    return None

# Routes
@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with sqlite3.connect(DATABASE) as db:
        user = get_user(db, form_data.username)
        if not user or not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token = create_jwt_token(user.email)
        return Token(token=token, message="Login successful")

@app.post("/register", response_model=Message)
async def register(user: User):
    with sqlite3.connect(DATABASE) as db:
        cursor = db.cursor()
        hashed_password = get_password_hash(user.password)
        try:
            cursor.execute("INSERT INTO users (email, password, name) VALUES (?, ?, ?)",
                           (user.email, hashed_password, user.name))
            db.commit()
            return Message(message="Registration successful")
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already in use or invalid data")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)