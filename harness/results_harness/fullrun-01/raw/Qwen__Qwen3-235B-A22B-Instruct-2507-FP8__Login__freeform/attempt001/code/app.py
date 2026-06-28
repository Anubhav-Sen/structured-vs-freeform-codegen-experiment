import os
import sqlite3
import jwt
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Request, Form, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

# Initialize FastAPI app
app = FastAPI()

# Templates directory
templates = Jinja2Templates(directory="templates")

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.getenv("APP_SECRET", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Database initialization
def init_db():
    conn = sqlite3.connect('db.sqlite3')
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
    conn.close()

# Call init_db to ensure the database and table exist
init_db()

# Pydantic models
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class TokenResponse(BaseModel):
    token: str
    message: str

class MessageResponse(BaseModel):
    message: str

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_user_by_email(email: str):
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

# API Endpoints
@app.post("/login", response_model=TokenResponse)
def login(user: UserLogin):
    db_user = get_user_by_email(user.email)
    if db_user is None or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user["email"]}, expires_delta=access_token_expires
    )
    return {"token": access_token, "message": "Login successful"}

@app.post("/register", response_model=MessageResponse)
def register(user: UserRegister):
    try:
        # Validate email format
        valid = validate_email(user.email)
        email = valid.email
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    # Check if user already exists
    if get_user_by_email(email):
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    # Hash password and store user
    hashed_password = hash_password(user.password)
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (email, password, name) VALUES (?, ?, ?)",
            (email, hashed_password, user.name)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    conn.close()
    
    return {"message": "Registration successful"}

# HTML Endpoints for login and register pages
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

# Create templates directory and files if they don't exist
if not os.path.exists("templates"):
    os.makedirs("templates")

# Login HTML template
login_html = """
<!DOCTYPE html>
<html>
<head>
    <title>Login</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .form { max-width: 400px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
        input[type="email"], input[type="password"] { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ccc; border-radius: 4px; }
        input[type="submit"] { width: 100%; padding: 10px; background-color: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
        input[type="submit"]:hover { background-color: #0056b3; }
        .links { text-align: center; margin-top: 20px; }
        .links a { margin: 0 10px; color: #007bff; text-decoration: none; }
        .links a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="form">
        <h2>Login</h2>
        <form method="post">
            <input type="email" name="email" placeholder="Email" required />
            <input type="password" name="password" placeholder="Password" required />
            <input type="submit" value="Login" />
        </form>
        <div class="links">
            <a href="/register">Create an account</a>
        </div>
    </div>
</body>
</html>
"""

# Register HTML template
register_html = """
<!DOCTYPE html>
<html>
<head>
    <title>Register</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .form { max-width: 400px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
        input[type="text"], input[type="email"], input[type="password"] { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ccc; border-radius: 4px; }
        input[type="submit"] { width: 100%; padding: 10px; background-color: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
        input[type="submit"]:hover { background-color: #0056b3; }
        .links { text-align: center; margin-top: 20px; }
        .links a { margin: 0 10px; color: #007bff; text-decoration: none; }
        .links a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="form">
        <h2>Register</h2>
        <form method="post">
            <input type="text" name="name" placeholder="Full Name" required />
            <input type="email" name="email" placeholder="Email" required />
            <input type="password" name="password" placeholder="Password" required />
            <input type="submit" value="Register" />
        </form>
        <div class="links">
            <a href="/login">Already have an account?</a>
        </div>
    </div>
</body>
</html>
"""

# Write templates to files
with open("templates/login.html", "w") as f:
    f.write(login_html)

with open("templates/register.html", "w") as f:
    f.write(register_html)

# Form-based login and registration (for web interface)
@app.post("/login", response_class=HTMLResponse)
async def login_form(request: Request, email: str = Form(...), password: str = Form(...)):
    try:
        user = UserLogin(email=email, password=password)
        response = login(user)
        return f"""
        <html>
            <body>
                <h2>Login Successful</h2>
                <p>Token: {response['token']}</p>
                <a href="/login">Login again</a>
            </body>
        </html>
        """
    except HTTPException:
        return """
        <html>
            <body>
                <h2>Login Failed</h2>
                <p>Invalid email or password.</p>
                <a href="/login">Try again</a>
            </body>
        </html>
        """

@app.post("/register", response_class=HTMLResponse)
async def register_form(request: Request, name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    try:
        user = UserRegister(email=email, password=password, name=name)
        response = register(user)
        return """
        <html>
            <body>
                <h2>Registration Successful</h2>
                <p>""" + response['message'] + """</p>
                <a href="/login">Login now</a>
            </body>
        </html>
        """
    except HTTPException:
        return """
        <html>
            <body>
                <h2>Registration Failed</h2>
                <p>Email already in use or invalid data.</p>
                <a href="/register">Try again</a>
            </body>
        </html>
        """

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)