from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, constr
import sqlite3
import os

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS associations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                credit_card TEXT NOT NULL,
                phone TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

class AssociateCardRequest(BaseModel):
    credit_card: constr(min_length=1)
    phone: constr(min_length=1)

class RetrieveCardsRequest(BaseModel):
    phone_numbers: list[constr(min_length=1)]

@app.post("/associate_card", status_code=201)
def associate_card(request: AssociateCardRequest):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO associations (credit_card, phone) VALUES (?, ?)
        ''', (request.credit_card, request.phone))
        conn.commit()
    return {"message": "Association created successfully"}

@app.post("/retrieve_cards", status_code=200)
def retrieve_cards(request: RetrieveCardsRequest):
    if not request.phone_numbers:
        raise HTTPException(status_code=400, detail="Invalid request: phone_numbers is required")

    placeholders = ', '.join('?' for _ in request.phone_numbers)
    query = f'''
        SELECT credit_card FROM associations
        WHERE phone IN ({placeholders})
        GROUP BY credit_card
        HAVING COUNT(DISTINCT phone) = {len(request.phone_numbers)}
    '''
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, request.phone_numbers)
        card_numbers = [row[0] for row in cursor.fetchall()]

    if not card_numbers:
        raise HTTPException(status_code=404, detail="No matching credit cards found")

    return {"card_numbers": card_numbers}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)