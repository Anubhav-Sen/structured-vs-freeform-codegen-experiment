import sqlite3
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import List
import os
import json

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS associations
    (credit_card TEXT, phone TEXT)
''')
conn.commit()

# Define a Pydantic model for the request body of the /associate_card endpoint
class AssociateCardRequest(BaseModel):
    credit_card: str
    phone: str

# Define a Pydantic model for the request body of the /retrieve_cards endpoint
class RetrieveCardsRequest(BaseModel):
    phone_numbers: List[str]

# Define a Pydantic model for the response body of the /retrieve_cards endpoint
class RetrieveCardsResponse(BaseModel):
    card_numbers: List[str]

# Define the /associate_card endpoint
@app.post("/associate_card", status_code=201)
async def associate_card(request: AssociateCardRequest):
    # Insert the association into the database
    cursor.execute('INSERT INTO associations VALUES (?, ?)', (request.credit_card, request.phone))
    conn.commit()
    return {"message": "Association created successfully"}

# Define the /retrieve_cards endpoint
@app.post("/retrieve_cards", response_model=RetrieveCardsResponse)
async def retrieve_cards(request: RetrieveCardsRequest):
    # Retrieve the credit card numbers associated with all the given phone numbers
    cursor.execute('''
        SELECT credit_card
        FROM associations
        WHERE phone IN (%s)
        GROUP BY credit_card
        HAVING COUNT(DISTINCT phone) = %s
    ''' % (', '.join('?' for _ in request.phone_numbers), len(request.phone_numbers)), request.phone_numbers)
    rows = cursor.fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="No matching credit cards found")
    return {"card_numbers": [row[0] for row in rows]}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)