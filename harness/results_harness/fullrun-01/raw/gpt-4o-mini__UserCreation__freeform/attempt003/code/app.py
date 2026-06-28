import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional
import jwt
from dotenv import load_dotenv

load_dotenv()

DATABASE = 'db.sqlite3'
APP_SECRET = os.getenv("APP_SECRET")

app = FastAPI()

# Database setup
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invitations (
                email TEXT PRIMARY KEY,
                invite_id TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_name TEXT PRIMARY KEY,
                password TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

class InviteUserRequest(BaseModel):
    email: EmailStr

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

@app.post("/invite_user")
async def invite_user(request: InviteUserRequest):
    email = request.email
    invite_id = jwt.encode({"email": email}, APP_SECRET, algorithm="HS256")

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT invite_id FROM invitations WHERE email = ?", (email,))
        row = cursor.fetchone()

        if row:
            invite_id = row[0]
        else:
            cursor.execute("INSERT INTO invitations (email, invite_id) VALUES (?, ?)", (email, invite_id))
            conn.commit()

    return {"invite_id": invite_id, "message": "Invitation created or retrieved successfully."}

@app.post("/create_user")
async def create_user(request: CreateUserRequest):
    invite_id = request.invite_id
    user_name = request.user_name
    password = request.password

    try:
        decoded = jwt.decode(invite_id, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid invite_id")

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_name FROM users WHERE user_name = ?", (user_name,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")

        cursor.execute("INSERT INTO users (user_name, password) VALUES (?, ?)", (user_name, password))
        conn.commit()

    return {"message": "User created successfully."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)