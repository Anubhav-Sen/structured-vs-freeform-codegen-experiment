import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
APP_SECRET = os.getenv("APP_SECRET")

# Initialize FastAPI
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

# Pydantic models
class AssociateCardRequest(BaseModel):
    credit_card: str
    phone: str

class RetrieveCardsRequest(BaseModel):
    phone_numbers: list[str]

class RetrieveCardsResponse(BaseModel):
    card_numbers: list[str]

# API Endpoints
@app.post("/associate_card", status_code=201)
async def associate_card(request: AssociateCardRequest):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO associations (credit_card, phone) VALUES (?, ?)
        ''', (request.credit_card, request.phone))
        conn.commit()
    return {"message": "Association created successfully"}

@app.post("/retrieve_cards", response_model=RetrieveCardsResponse)
async def retrieve_cards(request: RetrieveCardsRequest):
    if not request.phone_numbers:
        raise HTTPException(status_code=400, detail="Invalid request")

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
        rows = cursor.fetchall()
    
    card_numbers = [row[0] for row in rows]
    
    if not card_numbers:
        raise HTTPException(status_code=404, detail="Not found")
    
    return RetrieveCardsResponse(card_numbers=card_numbers)

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)