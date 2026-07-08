import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, jwt
from email_validator import validate_email, EmailNotValidError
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

# Create the invites table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS invites
    (id TEXT PRIMARY KEY, email TEXT UNIQUE)
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the token expiration time
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Define the user model
class User(BaseModel):
    username: str
    password: str
    email: str

# Define the invite model
class Invite(BaseModel):
    email: str

# Define the create user model
class CreateUser(BaseModel):
    invite_id: str
    username: str
    password: str

# Function to verify password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Function to get password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Function to create access token
def create_access_token(data: dict, expires_delta: Optional[int] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = int(os.environ.get('ACCESS_TOKEN_EXPIRE_MINUTES', 30))
        to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, APP_SECRET, algorithm="HS256")
    return encoded_jwt

# Function to get current user
async def get_current_user(token: str):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return username

# Create an invitation
@app.post("/invite_user")
async def create_invite(invite: Invite):
    try:
        # Validate the email
        validate_email(invite.email)
    except EmailNotValidError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Check if the email is already invited
    cursor.execute('SELECT id FROM invites WHERE email = ?', (invite.email,))
    if cursor.fetchone():
        # If the email is already invited, return the invite id
        cursor.execute('SELECT id FROM invites WHERE email = ?', (invite.email,))
        invite_id = cursor.fetchone()[0]
        return {"invite_id": invite_id, "message": "Invitation already exists"}
    else:
        # If the email is not invited, create a new invitation
        import uuid
        invite_id = str(uuid.uuid4())
        cursor.execute('INSERT INTO invites (id, email) VALUES (?, ?)', (invite_id, invite.email))
        conn.commit()
        return {"invite_id": invite_id, "message": "Invitation created"}

# Create a user
@app.post("/create_user")
async def create_user(create_user: CreateUser):
    # Check if the invite id is valid
    cursor.execute('SELECT email FROM invites WHERE id = ?', (create_user.invite_id,))
    invite = cursor.fetchone()
    if not invite:
        raise HTTPException(status_code=401, detail="Invalid invite_id")
    
    # Check if the username is already taken
    cursor.execute('SELECT * FROM users WHERE username = ?', (create_user.username,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Username already exists. Try providing different username.")
    
    # Create a new user
    hashed_password = get_password_hash(create_user.password)
    cursor.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)', (create_user.username, hashed_password, invite[0]))
    conn.commit()
    
    # Delete the invite
    cursor.execute('DELETE FROM invites WHERE id = ?', (create_user.invite_id,))
    conn.commit()
    
    return {"message": "User created"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)