import os
import sqlite3
from fastapi import FastAPI, HTTPException, Cookie, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from passlib.context import CryptContext
import jwt
from typing import Optional

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the merchants table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        email TEXT PRIMARY KEY,
        name TEXT,
        password TEXT
    )
''')

# Create the wares table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        price REAL,
        merchant_email TEXT
    )
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the merchant model
class Merchant(BaseModel):
    email: str
    name: str
    password: str

# Define the ware model
class Ware(BaseModel):
    name: str
    description: str
    price: float

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the upload wares model
class UploadWares(BaseModel):
    csv: str

# Define the APP_SECRET
APP_SECRET = os.environ.get('APP_SECRET')

# Register a new merchant
@app.post("/merchants/register")
async def register_merchant(merchant: Merchant):
    # Check if the merchant already exists
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Merchant already exists")

    # Hash the password
    hashed_password = pwd_context.hash(merchant.password)

    # Insert the merchant into the database
    cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)", (merchant.email, merchant.name, hashed_password))
    conn.commit()

    return Response(status_code=201)

# Login a merchant
@app.post("/merchants/login")
async def login_merchant(login: Login, response: Response):
    # Check if the merchant exists
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (login.email,))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail={"error": "Invalid email or password"})

    # Check if the password is correct
    if not pwd_context.verify(login.password, merchant[2]):
        raise HTTPException(status_code=401, detail={"error": "Invalid email or password"})

    # Generate a JWT token
    token = jwt.encode({"email": login.email}, APP_SECRET, algorithm="HS256")

    # Set the AUTH_COOKIE
    response.set_cookie("AUTH_COOKIE", token)

    return Response(content="Login successful", status_code=200)

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(upload_wares: UploadWares, auth_cookie: Optional[str] = Cookie(None)):
    # Check if the AUTH_COOKIE is set
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Parse the CSV
    try:
        wares = [ware.split(",") for ware in upload_wares.csv.split("\n")]
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

    # Insert the wares into the database
    for ware in wares:
        if len(ware) != 3:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        cursor.execute("INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)", (ware[0], ware[1], float(ware[2]), token["email"]))
    conn.commit()

    return Response(status_code=200)

# Get wares
@app.get("/wares")
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, auth_cookie: Optional[str] = Cookie(None)):
    # Check if the AUTH_COOKIE is set
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Query the wares
    query = "SELECT name, price, description, merchant_email FROM wares"
    params = []
    if minPrice:
        query += " WHERE price >= ?"
        params.append(minPrice)
    if maxPrice:
        if "WHERE" in query:
            query += " AND price <= ?"
        else:
            query += " WHERE price <= ?"
        params.append(maxPrice)
    cursor.execute(query, params)

    # Fetch the wares
    wares = cursor.fetchall()

    # Render the HTML table
    html = """
    <table>
        <tr>
            <th>Name</th>
            <th>Price</th>
            <th>Description</th>
            <th>Merchant Email</th>
        </tr>
    """
    for ware in wares:
        html += f"""
        <tr>
            <td>{ware[0]}</td>
            <td>{ware[1]}</td>
            <td>{ware[2]}</td>
            <td>{ware[3]}</td>
        </tr>
        """
    html += """
    </table>
    """

    return HTMLResponse(content=html, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)