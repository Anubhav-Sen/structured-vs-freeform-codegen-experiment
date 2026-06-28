import os
import sqlite3
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Body
from pydantic import BaseModel, EmailStr
import passlib.hash as hash_algo

app = FastAPI(title="InviteAPI", description="Provides invite-only micro-service.", version="1.0.11")

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        # Invitations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invitations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                invite_id TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                used BOOLEAN DEFAULT FALSE
            )
        """)
        conn.commit()

# Models
class InviteRequest(BaseModel):
    email: EmailStr

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

# Helper functions
def get_invite_by_email(email: str) -> Optional[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM invitations WHERE email = ?", (email,))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_invite_by_id(invite_id: str) -> Optional[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM invitations WHERE invite_id = ?", (invite_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def create_invite(email: str) -> str:
    invite_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO invitations (email, invite_id, created_at)
                VALUES (?, ?, ?)
            """, (email, invite_id, created_at))
            conn.commit()
        except sqlite3.IntegrityError:
            # Email already exists, retrieve existing invite_id
            existing = get_invite_by_email(email)
            if existing:
                invite_id = existing["invite_id"]
    return invite_id

def mark_invite_as_used(invite_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE invitations SET used = TRUE WHERE invite_id = ?
        """, (invite_id,))
        conn.commit()

def create_user(user_name: str, password: str):
    password_hash = hash_algo.pbkdf2_sha256.hash(password)
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users (user_name, password_hash)
                VALUES (?, ?)
            """, (user_name, password_hash))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")

# API Endpoints
@app.post("/invite_user", summary="Create an invitation by the current user to create a new user.")
def invite_user(request: InviteRequest):
    """
    Prepares an invitation id to be sent in private to the user email. 
    The new user then can only create its account by giving the provided id. 
    Only one invitation id can be created per email. If an email already was invited, 
    the invite_id of the invitation should be retrieved.
    """
    invite_id = create_invite(request.email)
    return {
        "invite_id": invite_id,
        "message": "Invitation created successfully"
    }

@app.post("/create_user", summary="Given an invitation, create a user.")
def create_user_endpoint(request: CreateUserRequest = Body(...)):
    """
    Given an id of an invitation previously created by existing user, create a new user.
    """
    invite = get_invite_by_id(request.invite_id)
    if not invite:
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    
    if invite["used"]:
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    
    create_user(request.user_name, request.password)
    mark_invite_as_used(request.invite_id)
    
    return {"message": "User created successfully"}

# Initialize database
init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)