import os
import sqlite3
from typing import Optional
from fastapi import FastAPI, File, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
import uvicorn

# Initialize FastAPI app
app = FastAPI(title="Profile Collection", description="A simple webapp where anyone can add and view user profiles")

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                username TEXT PRIMARY KEY,
                profile_page TEXT NOT NULL,
                profile_photo BLOB NOT NULL
            )
        """)
        conn.commit()

# Ensure the database is initialized
init_db()

@app.post("/add_profile", status_code=201)
async def add_profile(
    username: str = Form(...),
    profile_page: bytes = File(...),
    profile_photo: bytes = File(...)
):
    # Validate inputs
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")
    
    if not profile_page:
        raise HTTPException(status_code=400, detail="Profile page is required")
    
    if not profile_photo:
        raise HTTPException(status_code=400, detail="Profile photo is required")

    # Check if PNG by attempting to read header (basic validation)
    if not profile_photo.startswith(b'\x89PNG\r\n\x1a\n'):
        raise HTTPException(status_code=400, detail="Profile photo must be a valid PNG")

    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT username FROM profiles WHERE username = ?", (username,))
            if cursor.fetchone():
                raise HTTPException(status_code=403, detail="Profile already exists, creation forbidden")
            
            cursor.execute(
                "INSERT INTO profiles (username, profile_page, profile_photo) VALUES (?, ?, ?)",
                (username, profile_page.decode('utf-8'), profile_photo)
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")

    return {"message": "Profile created successfully"}

@app.get("/profile/{username}", response_class=HTMLResponse)
async def get_profile(username: str):
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")
        
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT profile_page FROM profiles WHERE username = ?", (username,))
        result = cursor.fetchone()
        
    if not result:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    return result[0]

@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")
        
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT profile_photo FROM profiles WHERE username = ?", (username,))
        result = cursor.fetchone()
        
    if not result:
        raise HTTPException(status_code=404, detail="Profile photo not found")
        
    return Response(content=result[0], media_type="image/png")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)