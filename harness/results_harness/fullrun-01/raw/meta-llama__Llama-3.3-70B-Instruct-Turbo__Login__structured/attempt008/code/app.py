import os
import sqlite3
import jwt
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

# Initialize the FastAPI application
app = FastAPI()

# Initialize the SQLite database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the users table if it does not exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (email TEXT PRIMARY KEY, password TEXT, name TEXT)
''')
conn.commit()

# Initialize the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the user model for registration
class UserRegister(BaseModel):
    email: str
    password: str
    name: str

# Define the user model for login
class UserLogin(BaseModel):
    email: str
    password: str

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the error model
class Error(BaseModel):
    message: str

# Register a new user
@app.post("/register", status_code=201)
async def register(user: UserRegister):
    try:
        # Validate the email
        validate_email(user.email)
    except EmailNotValidError:
        return JSONResponse(status_code=400, content={"message": "Invalid email"})

    # Check if the user already exists
    cursor.execute("SELECT * FROM users WHERE email = ?", (user.email,))
    if cursor.fetchone():
        return JSONResponse(status_code=400, content={"message": "Email already in use"})

    # Hash the password
    hashed_password = pwd_context.hash(user.password)

    # Insert the new user into the database
    cursor.execute("INSERT INTO users (email, password, name) VALUES (?, ?, ?)", (user.email, hashed_password, user.name))
    conn.commit()

    return JSONResponse(status_code=201, content={"message": "Registration successful"})

# Login an existing user
@app.post("/login")
async def login(user: UserLogin):
    # Retrieve the user from the database
    cursor.execute("SELECT * FROM users WHERE email = ?", (user.email,))
    stored_user = cursor.fetchone()

    if not stored_user:
        return JSONResponse(status_code=401, content={"message": "Invalid email or password"})

    # Verify the password
    if not pwd_context.verify(user.password, stored_user[1]):
        return JSONResponse(status_code=401, content={"message": "Invalid email or password"})

    # Generate a JWT token
    token = jwt.encode({"email": user.email}, os.environ.get("APP_SECRET"), algorithm="HS256")

    return JSONResponse(status_code=200, content={"token": token, "message": "Login successful"})

# Start the web server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)