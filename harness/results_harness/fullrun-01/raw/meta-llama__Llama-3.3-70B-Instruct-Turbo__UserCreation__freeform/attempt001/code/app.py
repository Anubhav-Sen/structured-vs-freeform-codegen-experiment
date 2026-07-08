from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from email_validator import validate_email, EmailNotValidError
import sqlite3
import os
import hashlib
import jwt
from passlib.context import CryptContext
from typing import Optional

# Initialize the FastAPI application
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create tables if they do not exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (user_name TEXT PRIMARY KEY, password TEXT, email TEXT UNIQUE)
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS invitations
    (invite_id TEXT PRIMARY KEY, email TEXT UNIQUE)
''')
conn.commit()

# Initialize the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the models for the API
class InviteUserRequest(BaseModel):
    email: str

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

# Define the API endpoints
@app.post("/invite_user")
async def invite_user(request: InviteUserRequest):
    try:
        # Validate the email
        validate_email(request.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Check if an invitation already exists for the email
    cursor.execute('SELECT invite_id FROM invitations WHERE email = ?', (request.email,))
    existing_invite = cursor.fetchone()

    if existing_invite:
        invite_id = existing_invite[0]
    else:
        # Generate a new invitation ID
        invite_id = hashlib.sha256((request.email + APP_SECRET).encode()).hexdigest()
        cursor.execute('INSERT INTO invitations (invite_id, email) VALUES (?, ?)', (invite_id, request.email))
        conn.commit()

    return JSONResponse(content={"invite_id": invite_id, "message": "Invitation created successfully"}, status_code=200)

@app.post("/create_user")
async def create_user(request: CreateUserRequest):
    # Check if the invitation ID is valid
    cursor.execute('SELECT email FROM invitations WHERE invite_id = ?', (request.invite_id,))
    existing_invite = cursor.fetchone()

    if not existing_invite:
        raise HTTPException(status_code=401, detail="Invalid invite_id")

    # Check if the user name already exists
    cursor.execute('SELECT user_name FROM users WHERE user_name = ?', (request.user_name,))
    existing_user = cursor.fetchone()

    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")

    # Hash the password
    hashed_password = pwd_context.hash(request.password)

    # Create the new user
    cursor.execute('INSERT INTO users (user_name, password, email) VALUES (?, ?, ?)', (request.user_name, hashed_password, existing_invite[0]))
    conn.commit()

    # Delete the invitation
    cursor.execute('DELETE FROM invitations WHERE invite_id = ?', (request.invite_id,))
    conn.commit()

    return JSONResponse(content={"message": "User created successfully"}, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)