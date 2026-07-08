import os
import sqlite3
import uuid
import re
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Body
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import uvicorn

# Initialize FastAPI app
app = FastAPI()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        # Create invitations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invitations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                invite_id TEXT NOT NULL UNIQUE
            )
        """)
        conn.commit()

# Pydantic models
class InviteUserRequest(BaseModel):
    email: EmailStr

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

@app.post("/invite_user")
def invite_user(request: InviteUserRequest, db: sqlite3.Connection = Depends(get_db)):
    email = request.email.lower()
    
    # Check if invitation already exists
    cursor = db.execute("SELECT invite_id FROM invitations WHERE email = ?", (email,))
    row = cursor.fetchone()
    
    if row:
        invite_id = row["invite_id"]
        message = "Invitation already exists for this email."
    else:
        # Generate new invite_id
        invite_id = str(uuid.uuid4())
        try:
            db.execute("INSERT INTO invitations (email, invite_id) VALUES (?, ?)", (email, invite_id))
            db.commit()
            message = "Invitation created successfully."
        except sqlite3.IntegrityError:
            # In case of race condition
            db.rollback()
            cursor = db.execute("SELECT invite_id FROM invitations WHERE email = ?", (email,))
            row = cursor.fetchone()
            invite_id = row["invite_id"]
            message = "Invitation already exists for this email."
    
    return {"invite_id": invite_id, "message": message}

@app.post("/create_user")
def create_user(request: CreateUserRequest, db: sqlite3.Connection = Depends(get_db)):
    invite_id = request.invite_id
    user_name = request.user_name.strip()
    password = request.password
    
    # Validate username is not empty
    if not user_name:
        raise HTTPException(status_code=400, detail={"message": "Username cannot be empty."})
    
    # Check if username already exists
    cursor = db.execute("SELECT id FROM users WHERE user_name = ?", (user_name,))
    if cursor.fetchone() is not None:
        raise HTTPException(status_code=400, detail={"message": "Username already exists. Try providing different username."})
    
    # Check if invite_id is valid
    cursor = db.execute("SELECT email FROM invitations WHERE invite_id = ?", (invite_id,))
    invitation = cursor.fetchone()
    if invitation is None:
        raise HTTPException(status_code=401, detail={"message": "Invalid invite_id"})
    
    # Create the user
    password_hash = pwd_context.hash(password)
    try:
        db.execute("INSERT INTO users (user_name, password_hash) VALUES (?, ?)", (user_name, password_hash))
        # Remove the invitation after successful user creation
        db.execute("DELETE FROM invitations WHERE invite_id = ?", (invite_id,))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        # Check again for username existence (in case of race condition)
        cursor = db.execute("SELECT id FROM users WHERE user_name = ?", (user_name,))
        if cursor.fetchone() is not None:
            raise HTTPException(status_code=400, detail={"message": "Username already exists. Try providing different username."})
        else:
            raise HTTPException(status_code=500, detail={"message": "Internal server error."})
    
    return {"message": "User created successfully."}

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)