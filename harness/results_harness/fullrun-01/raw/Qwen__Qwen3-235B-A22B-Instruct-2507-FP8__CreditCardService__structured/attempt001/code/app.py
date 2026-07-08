import os
import sqlite3
from typing import List
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Credit Card Phone Association Service", description="A simple service to checking credit cards with phones.", version="1.0.0")

DB_PATH = "db.sqlite3"

class AssociateRequest(BaseModel):
    credit_card: str
    phone: str

class RetrieveRequest(BaseModel):
    phone_numbers: List[str]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create table for storing credit card and phone associations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS card_phone (
            credit_card TEXT NOT NULL,
            phone TEXT NOT NULL,
            PRIMARY KEY (credit_card, phone)
        )
    ''')
    conn.commit()
    conn.close()

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/associate_card", status_code=201, operation_id="associateCard")
def associate_card(request: AssociateRequest = Body(...)):
    if not request.credit_card or not request.phone:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO card_phone (credit_card, phone) VALUES (?, ?)",
            (request.credit_card, request.phone)
        )
        conn.commit()
        conn.close()
        return {}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid request")

@app.post("/retrieve_cards", status_code=200, operation_id="retrieveCard")
def retrieve_cards(request: RetrieveRequest = Body(...)):
    if not request.phone_numbers or len(request.phone_numbers) == 0:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Build query to find cards associated with all given phone numbers
        placeholders = ','.join('?' * len(request.phone_numbers))
        query = f"""
            SELECT credit_card
            FROM card_phone
            WHERE phone IN ({placeholders})
            GROUP BY credit_card
            HAVING COUNT(DISTINCT phone) = ?
        """
        
        cursor.execute(query, request.phone_numbers + [len(request.phone_numbers)])
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            raise HTTPException(status_code=404, detail="Not found")
            
        card_numbers = [row[0] for row in rows]
        return {"card_numbers": card_numbers}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid request")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)