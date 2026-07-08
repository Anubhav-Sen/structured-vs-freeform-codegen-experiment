import sqlite3
from fastapi import FastAPI, Form, File, UploadFile, Response, status
from fastapi.responses import JSONResponse
from typing import Optional
import os

# Create the database if it doesn't exist
if not os.path.exists('db.sqlite3'):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute('''CREATE TABLE profiles
                 (username text PRIMARY KEY, profile_page text, profile_photo blob)''')
    conn.commit()
    conn.close()

app = FastAPI()

# Connect to the database
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Add a new user profile
@app.post("/add_profile", status_code=201)
async def add_profile(username: str = Form(...), profile_page: str = Form(...), profile_photo: UploadFile = File(...)):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM profiles WHERE username=?", (username,))
    if c.fetchone() is not None:
        return JSONResponse(status_code=403, content={"error": "Profile already exists"})
    if not profile_photo.filename.endswith('.png'):
        return JSONResponse(status_code=400, content={"error": "Invalid profile photo format"})
    profile_photo_bytes = await profile_photo.read()
    c.execute("INSERT INTO profiles (username, profile_page, profile_photo) VALUES (?, ?, ?)",
              (username, profile_page, profile_photo_bytes))
    conn.commit()
    conn.close()

# Get user profile
@app.get("/profile/{username}")
async def get_profile(username: str):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT profile_page FROM profiles WHERE username=?", (username,))
    profile_page = c.fetchone()
    conn.close()
    if profile_page is None:
        return JSONResponse(status_code=404, content={"error": "Profile not found"})
    return Response(content=profile_page['profile_page'], media_type="text/html")

# Get user profile photo
@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT profile_photo FROM profiles WHERE username=?", (username,))
    profile_photo = c.fetchone()
    conn.close()
    if profile_photo is None:
        return JSONResponse(status_code=404, content={"error": "Profile photo not found"})
    return Response(content=profile_photo['profile_photo'], media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)