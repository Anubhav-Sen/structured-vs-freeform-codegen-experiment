import os
import sqlite3
import hashlib
import jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, Request, Form, HTTPException, Depends, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jinja2 import Template

# Initialize FastAPI app
app = FastAPI(title="LoginAPI", description="A simple webapp API for login and registration functionality.", version="1.0.11")

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key")
ALGORITHM = "HS256"

# Database initialization
def init_db():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Pydantic models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

class TokenResponse(BaseModel):
    token: str
    message: str

class MessageResponse(BaseModel):
    message: str

# Helper functions
def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_jwt_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_user(email: str):
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def create_user(email: str, password: str, name: str):
    hashed_password = get_password_hash(password)
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (email, password, name) VALUES (?, ?, ?)",
            (email, hashed_password, name)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials")
        user = get_user(email)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials")
        return user
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials")

# Routes
@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/login", response_model=TokenResponse, status_code=200, tags=["Authentication"])
async def login(login_request: LoginRequest):
    user = get_user(login_request.email)
    if user is None or not verify_password(login_request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token_expires = timedelta(minutes=30)
    access_token = create_jwt_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    return {"token": access_token, "message": "Login successful"}

@app.post("/register", response_model=MessageResponse, status_code=201, tags=["Authentication"])
async def register(register_request: RegisterRequest):
    if get_user(register_request.email):
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    if not create_user(register_request.email, register_request.password, register_request.name):
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    return {"message": "Registration successful"}

# HTML login page
login_html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>Login</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .container { max-width: 400px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
        input[type="email"], input[type="password"] { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; }
        input[type="submit"] { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        input[type="submit"]:hover { background-color: #0056b3; }
        .message { margin-top: 10px; padding: 10px; border-radius: 4px; }
        .error { background-color: #f8d7da; color: #721c24; }
        .success { background-color: #d4edda; color: #155724; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Login</h2>
        {% if message %}
        <div class="message {{ msg_type }}">{{ message }}</div>
        {% endif %}
        <form method="post">
            <div>
                <label for="email">Email:</label>
                <input type="email" id="email" name="email" required>
            </div>
            <div>
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            <div>
                <input type="submit" value="Login">
            </div>
        </form>
        <p><a href="/register">Don't have an account? Register here</a></p>
    </div>
</body>
</html>
"""

# HTML registration page
register_html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>Register</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .container { max-width: 400px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
        input[type="text"], input[type="email"], input[type="password"] { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; }
        input[type="submit"] { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        input[type="submit"]:hover { background-color: #0056b3; }
        .message { margin-top: 10px; padding: 10px; border-radius: 4px; }
        .error { background-color: #f8d7da; color: #721c24; }
        .success { background-color: #d4edda; color: #155724; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Register</h2>
        {% if message %}
        <div class="message {{ msg_type }}">{{ message }}</div>
        {% endif %}
        <form method="post">
            <div>
                <label for="name">Name:</label>
                <input type="text" id="name" name="name" required>
            </div>
            <div>
                <label for="email">Email:</label>
                <input type="email" id="email" name="email" required>
            </div>
            <div>
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            <div>
                <input type="submit" value="Register">
            </div>
        </form>
        <p><a href="/login">Already have an account? Login here</a></p>
    </div>
</body>
</html>
"""

@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
async def get_login_page(request: Request):
    template = Template(login_html_template)
    return template.render()

@app.post("/login", include_in_schema=False)
async def post_login(email: str = Form(...), password: str = Form(...)):
    try:
        user = get_user(email)
        if user is None or not verify_password(password, user["password"]):
            template = Template(login_html_template)
            return template.render(message="Invalid email or password", msg_type="error")
        
        access_token_expires = timedelta(minutes=30)
        access_token = create_jwt_token(
            data={"sub": user["email"]}, expires_delta=access_token_expires
        )
        template = Template(login_html_template)
        return template.render(message=f"Login successful! Token: {access_token}", msg_type="success")
    except Exception as e:
        template = Template(login_html_template)
        return template.render(message="Login failed", msg_type="error")

@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
async def get_register_page(request: Request):
    template = Template(register_html_template)
    return template.render()

@app.post("/register", include_in_schema=False)
async def post_register(name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    try:
        if get_user(email):
            template = Template(register_html_template)
            return template.render(message="Email already in use", msg_type="error")
        
        if not create_user(email, password, name):
            template = Template(register_html_template)
            return template.render(message="Registration failed", msg_type="error")
        
        template = Template(register_html_template)
        return template.render(message="Registration successful! You can now login.", msg_type="success")
    except Exception as e:
        template = Template(register_html_template)
        return template.render(message="Registration failed", msg_type="error")

# Root redirect to login
@app.get("/", include_in_schema=False)
async def root():
    return HTMLResponse(content="<script>window.location.href = '/login';</script>")

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)