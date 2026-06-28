import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

# Database setup
DATABASE = 'db.sqlite3'

# Create tables if they don't exist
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

# FastAPI app
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# User model
class User(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserInDB(User):
    hashed_password: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_jwt_token(email: str):
    expiration = datetime.utcnow() + timedelta(hours=1)
    token = jwt.encode({"sub": email, "exp": expiration}, APP_SECRET, algorithm="HS256")
    return token

# Register endpoint
@app.post("/register")
async def register(user: User):
    try:
        hashed_password = get_password_hash(user.password)
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (email, password, name) VALUES (?, ?, ?)",
                           (user.email, hashed_password, user.name))
            conn.commit()
        return {"message": "Registration successful"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")

# Login endpoint
@app.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM users WHERE email = ?", (form_data.username,))
        user = cursor.fetchone()
        if user is None or not verify_password(form_data.password, user[0]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token = create_jwt_token(form_data.username)
        return {"token": token, "message": "Login successful"}

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)