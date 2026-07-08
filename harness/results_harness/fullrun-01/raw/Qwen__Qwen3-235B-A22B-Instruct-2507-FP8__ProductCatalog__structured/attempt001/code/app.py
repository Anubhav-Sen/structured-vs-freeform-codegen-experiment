import os
import sqlite3
import json
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

# Initialize FastAPI app
app = FastAPI(title="Product Catalog", description="Provides product catalog allowing multiple unstructured properties to be given and then searched for.", version="1.0.11")

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                name TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        """)
        conn.commit()

# Call init_db to ensure the database and table exist
init_db()

# Request models
class AddProductRequest(BaseModel):
    name: str
    # Additional properties are unstructured and can be any string key-value pairs
    class Config:
        extra = "allow"  # Allow additional fields

class UploadProductRequest(BaseModel):
    name: str
    data: str

class SearchRequest(BaseModel):
    query: str

class DownloadResponse(BaseModel):
    data: str

class SearchResponse(BaseModel):
    results: List[Dict[str, str]]

# Helper to convert row to dict
def dict_from_row(row):
    return {"name": row[0], "data": row[1]}

# Endpoint: Add a new product
@app.post("/add", status_code=201)
async def add_product(request: Request):
    try:
        body = await request.json()
        if not isinstance(body, dict) or "name" not in body:
            raise HTTPException(status_code=400, detail="Invalid input: 'name' is required.")
        
        name = body["name"]
        if not isinstance(name, str) or not name.strip():
            raise HTTPException(status_code=400, detail="Invalid input: 'name' must be a non-empty string.")
        
        # Store the entire JSON body (including unstructured properties) as a string in the database
        data_str = json.dumps(body)
        
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO products (name, data) VALUES (?, ?)", (name, data_str))
            except sqlite3.IntegrityError:
                # If product already exists, update it
                cursor.execute("UPDATE products SET data = ? WHERE name = ?", (data_str, name))
            conn.commit()
        
        return JSONResponse(status_code=201, content={})
    
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid input: Malformed JSON.")
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

# Endpoint: Download a product by name
@app.get("/download")
async def download_product(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Invalid input: 'name' is required.")
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT data FROM products WHERE name = ?", (name,))
        row = cursor.fetchone()
    
    if row is None:
        # Return empty data if product not found
        return JSONResponse(status_code=200, content={"data": ""})
    
    return JSONResponse(status_code=200, content={"data": row[0]})

# Endpoint: Upload (replace) product data
@app.post("/upload")
async def upload_product(request: Request):
    try:
        body = await request.json()
        if not isinstance(body, dict) or "name" not in body or "data" not in body:
            raise HTTPException(status_code=400, detail="Invalid upload query: 'name' and 'data' are required.")
        
        name = body["name"]
        data = body["data"]
        
        if not isinstance(name, str) or not name.strip():
            raise HTTPException(status_code=400, detail="Invalid upload query: 'name' must be a non-empty string.")
        if not isinstance(data, str):
            raise HTTPException(status_code=400, detail="Invalid upload query: 'data' must be a string.")
        
        # Validate that data is valid JSON (if non-empty)
        if data.strip():
            try:
                json.loads(data)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid upload query: 'data' must be valid JSON string.")
        
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO products (name, data) VALUES (?, ?)", (name, data))
            conn.commit()
        
        return JSONResponse(status_code=200, content={})
    
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid upload query: Malformed JSON.")
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid upload query")

# Endpoint: Search products
@app.get("/search")
async def search_products(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Invalid search query: 'query' is required.")
    
    if not isinstance(query, str):
        raise HTTPException(status_code=400, detail="Invalid search query: 'query' must be a string.")
    
    results = []
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, data FROM products")
        rows = cursor.fetchall()
    
    query_lower = query.lower()
    for row in rows:
        name, data_str = row
        # Always check name
        if query_lower in name.lower():
            try:
                data = json.loads(data_str)
                results.append(data)
            except json.JSONDecodeError:
                # If JSON is invalid, skip this entry
                continue
            continue
        
        # Check other properties in the data
        try:
            data = json.loads(data_str)
            match = False
            for key, value in data.items():
                if isinstance(value, str) and query_lower in value.lower():
                    match = True
                    break
            if match:
                results.append(data)
        except json.JSONDecodeError:
            continue
    
    return JSONResponse(status_code=200, content={"results": results})

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)