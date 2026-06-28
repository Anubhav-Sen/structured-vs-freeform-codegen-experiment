import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS associations
    (credit_card TEXT, phone TEXT)
''')
conn.commit()

# Define a Pydantic model for the associate card request body
class AssociateCardRequest(BaseModel):
    credit_card: str
    phone: str

# Define a Pydantic model for the retrieve cards request body
class RetrieveCardsRequest(BaseModel):
    phone_numbers: List[str]

# Define a Pydantic model for the retrieve cards response
class RetrieveCardsResponse(BaseModel):
    card_numbers: List[str]

# Define the associate card endpoint
@app.post("/associate_card")
async def associate_card(request: AssociateCardRequest):
    # Insert the association into the database
    cursor.execute('INSERT INTO associations VALUES (?, ?)', (request.credit_card, request.phone))
    conn.commit()
    return {"message": "Association created successfully"}, 201

# Define the retrieve cards endpoint
@app.post("/retrieve_cards")
async def retrieve_cards(request: RetrieveCardsRequest):
    # Get the phone numbers from the request
    phone_numbers = request.phone_numbers

    # Query the database for the associations
    cursor.execute('''
        SELECT credit_card
        FROM associations
        WHERE phone IN (%s)
        GROUP BY credit_card
        HAVING COUNT(DISTINCT phone) = %s
    ''' % (', '.join('?' for _ in phone_numbers), len(phone_numbers)), phone_numbers)
    rows = cursor.fetchall()

    # If no associations are found, return a 404
    if not rows:
        raise HTTPException(status_code=404, detail="Not found")

    # Return the credit card numbers
    return RetrieveCardsResponse(card_numbers=[row[0] for row in rows])

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)