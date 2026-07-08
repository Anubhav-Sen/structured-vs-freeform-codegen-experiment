from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Extra
from typing import Dict, Any, List
import sqlite3
import os

app = FastAPI()

DATABASE = 'db.sqlite3'

# Create a SQLite database and a table for products
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                properties TEXT NOT NULL
            )
        ''')
        conn.commit()

class Product(BaseModel):
    name: str
    properties: Dict[str, str] = {}

    class Config:
        extra = Extra.allow

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/add", status_code=201)
async def add_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO products (name, properties) VALUES (?, ?)
        ''', (product.name, str(product.properties)))
        conn.commit()
    return {"message": "Product successfully added"}

@app.get("/download")
async def download_product(name: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT properties FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        if row:
            return {"data": row[0]}
        else:
            raise HTTPException(status_code=404, detail="Product not found")

@app.post("/upload")
async def upload_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE products SET properties = ? WHERE name = ?
        ''', (str(product.properties), product.name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
        conn.commit()
    return {"message": "Product updated"}

@app.get("/search")
async def search_products(query: str = Query(...)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT name, properties FROM products')
        rows = cursor.fetchall()
        results = []
        for row in rows:
            name, properties = row
            if query in name or query in properties:
                results.append({"name": name, **eval(properties)})
        return {"results": results}