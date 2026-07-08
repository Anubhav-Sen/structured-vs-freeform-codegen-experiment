import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError
import jwt
from typing import Optional

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the users table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, email TEXT UNIQUE)
''')

# Create the invitations table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS invitations
    (id INTEGER PRIMARY KEY, invite_id TEXT UNIQUE, email TEXT UNIQUE)
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the user model
class User(BaseModel):
    username: str
    password: str
    email: str

# Define the invitation model
class Invitation(BaseModel):
    email: str

# Define the create user model
class CreateUser(BaseModel):
    invite_id: str
    username: str
    password: str

# Define the login model
class Login(BaseModel):
    username: str
    password: str

# Function to verify password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Function to get password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Function to generate a JWT token
def generate_token(data: dict, expires_delta: Optional[int] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + timedelta(seconds=expires_delta)
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, APP_SECRET, algorithm="HS256")
    return encoded_jwt

# Function to validate email
def validate_email_address(email: str):
    try:
        v = validate_email(email)
        email = v["email"]
        return email
    except EmailNotValidError as e:
        raise HTTPException(status_code=400, detail=str(e))

# Create an invitation
@app.post("/invite_user")
async def create_invitation(invitation: Invitation):
    email = validate_email_address(invitation.email)
    cursor.execute('SELECT invite_id FROM invitations WHERE email=?', (email,))
    row = cursor.fetchone()
    if row:
        return {"invite_id": row[0], "message": "Invitation already exists"}
    else:
        import uuid
        invite_id = str(uuid.uuid4())
        cursor.execute('INSERT INTO invitations (invite_id, email) VALUES (?, ?)', (invite_id, email))
        conn.commit()
        return {"invite_id": invite_id, "message": "Invitation created"}

# Create a user
@app.post("/create_user")
async def create_user(user: CreateUser):
    cursor.execute('SELECT email FROM invitations WHERE invite_id=?', (user.invite_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    email = row[0]
    cursor.execute('SELECT * FROM users WHERE username=?', (user.username,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")
    hashed_password = get_password_hash(user.password)
    cursor.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)', (user.username, hashed_password, email))
    conn.commit()
    cursor.execute('DELETE FROM invitations WHERE invite_id=?', (user.invite_id,))
    conn.commit()
    return {"message": "User created"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)