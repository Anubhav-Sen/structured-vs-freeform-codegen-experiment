import os
import sqlite3
import json
from typing import List
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uvicorn

app = FastAPI()

DB_PATH = "db.sqlite3"

class AssociateRequest(BaseModel):
    credit_card: str
    phone: str

class RetrieveRequest(BaseModel):
    phone_numbers: List[str]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create table for storing card-phone associations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS card_associations (
            credit_card TEXT NOT NULL,
            phone TEXT NOT NULL,
            PRIMARY KEY (credit_card, phone)
        )
    ''')
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/associate_card", status_code=201)
async def associate_card(request: AssociateRequest):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO card_associations (credit_card, phone) VALUES (?, ?)",
            (request.credit_card, request.phone)
        )
        conn.commit()
        conn.close()
        return {"message": "Association created successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")

@app.post("/retrieve_cards", status_code=200)
async def retrieve_cards(request: RetrieveRequest):
    if not request.phone_numbers:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # We need cards associated with ALL provided phone numbers
        placeholders = ','.join('?' * len(request.phone_numbers))
        query = f'''
            SELECT credit_card 
            FROM card_associations 
            WHERE phone IN ({placeholders})
            GROUP BY credit_card 
            HAVING COUNT(DISTINCT phone) = ?
        '''
        
        cursor.execute(query, request.phone_numbers + [len(request.phone_numbers)])
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            raise HTTPException(status_code=404, detail="No matching credit cards found")
            
        card_numbers = [row[0] for row in results]
        return {"card_numbers": card_numbers}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)