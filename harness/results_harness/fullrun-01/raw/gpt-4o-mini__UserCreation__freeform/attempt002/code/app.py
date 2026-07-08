import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, constr
from typing import Optional

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "default_secret")

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = "db.sqlite3"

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

# Pydantic models
class InviteUserRequest(BaseModel):
    email: EmailStr

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: constr(min_length=1)
    password: constr(min_length=6)

# In-memory storage for invite IDs (for demonstration purposes)
invite_counter = 0
invite_map = {}

@app.post("/invite_user")
async def invite_user(request: InviteUserRequest):
    global invite_counter
    email = request.email

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT invite_id FROM invitations WHERE email = ?", (email,))
        row = cursor.fetchone()

        if row:
            invite_id = row[0]
        else:
            invite_counter += 1
            invite_id = f"invite_{invite_counter}"
            cursor.execute("INSERT INTO invitations (email, invite_id) VALUES (?, ?)", (email, invite_id))
            conn.commit()

    return {"invite_id": invite_id, "message": "Invitation processed successfully."}

@app.post("/create_user")
async def create_user(request: CreateUserRequest):
    invite_id = request.invite_id
    user_name = request.user_name
    password = request.password

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT email FROM invitations WHERE invite_id = ?", (invite_id,))
        row = cursor.fetchone()

        if not row:
            raise HTTPException(status_code=401, detail="Invalid invite_id")

        cursor.execute("SELECT user_name FROM users WHERE user_name = ?", (user_name,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")

        cursor.execute("INSERT INTO users (user_name, password) VALUES (?, ?)", (user_name, password))
        cursor.execute("DELETE FROM invitations WHERE invite_id = ?", (invite_id,))
        conn.commit()

    return {"message": "User created successfully."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)