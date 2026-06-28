import sqlite3
import json
import os
from fastapi import FastAPI, HTTPException, Query, Body
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                name TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        """)
        conn.commit()

init_db()

@app.post("/add", status_code=201)
def add_product(product: Dict[str, Any] = Body(...)):
    if "name" not in product or not isinstance(product["name"], str):
        raise HTTPException(status_code=400, detail="Product must have a name field of type string")
    
    # Validate all values are strings
    for key, value in product.items():
        if not isinstance(value, str):
            raise HTTPException(status_code=400, detail=f"All properties must be strings. Property '{key}' is not a string.")
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO products (name, data) VALUES (?, ?)",
                (product["name"], json.dumps(product))
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return None

@app.get("/search", status_code=200)
def search_products(query: str = Query(...)):
    if not query:
        raise HTTPException(status_code=400, detail="Query parameter is required")
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM products")
            rows = cursor.fetchall()
            
            results = []
            for row in rows:
                product = json.loads(row[0])
                # Search in all fields (name and any other properties)
                if any(query.lower() in str(value).lower() for value in product.values()):
                    results.append(product)
                    
            return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/download", status_code=200)
def download_product(name: str = Query(...)):
    if not name:
        raise HTTPException(status_code=400, detail="Name parameter is required")
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM products WHERE name = ?", (name,))
            row = cursor.fetchone()
            
            if row is None:
                # Return empty data if product doesn't exist
                return {"data": json.dumps({})}
            
            return {"data": row[0]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/upload", status_code=200)
def upload_product(product_data: Dict[str, str] = Body(...)):
    if "name" not in product_data or "data" not in product_data:
        raise HTTPException(status_code=400, detail="Product must have name and data fields")
    
    if not isinstance(product_data["name"], str) or not isinstance(product_data["data"], str):
        raise HTTPException(status_code=400, detail="Name and data must be strings")
    
    try:
        # Validate that data is valid JSON
        data_json = json.loads(product_data["data"])
        
        # Ensure the data has a name field and it matches
        if "name" not in data_json:
            raise HTTPException(status_code=400, detail="Data JSON must contain a name field")
        
        if data_json["name"] != product_data["name"]:
            raise HTTPException(status_code=400, detail="Name in data JSON must match the name parameter")
            
        # Validate all values in the data are strings
        for key, value in data_json.items():
            if not isinstance(value, str):
                raise HTTPException(status_code=400, detail=f"All properties in data must be strings. Property '{key}' is not a string.")
        
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO products (name, data) VALUES (?, ?)",
                (product_data["name"], product_data["data"])
            )
            conn.commit()
            
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Data must be valid JSON")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)