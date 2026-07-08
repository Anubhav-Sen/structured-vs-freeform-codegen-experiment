import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import uvicorn

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS clicks
             (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT)''')

# Commit the changes
conn.commit()

class Click(BaseModel):
    id: int
    timestamp: str

@app.post("/click")
async def register_click():
    # Get the current timestamp
    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    
    # Insert the click into the database
    c.execute("INSERT INTO clicks (timestamp) VALUES (?)", (timestamp,))
    conn.commit()
    
    return {"message": "Click registered successfully"}, 201

@app.get("/clicks")
async def get_clicks(date: str, direction: str):
    # Check if the direction is valid
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction")
    
    # Get the clicks from the database
    c.execute("SELECT id, timestamp FROM clicks")
    clicks = c.fetchall()
    
    # Filter the clicks based on the date and direction
    filtered_clicks = []
    for click in clicks:
        click_date = click[1].split(" ")[0]
        if direction == "<" and click_date < date:
            filtered_clicks.append(Click(id=click[0], timestamp=click[1]))
        elif direction == ">" and click_date > date:
            filtered_clicks.append(Click(id=click[0], timestamp=click[1]))
        elif direction == "<=" and click_date <= date:
            filtered_clicks.append(Click(id=click[0], timestamp=click[1]))
        elif direction == ">=" and click_date >= date:
            filtered_clicks.append(Click(id=click[0], timestamp=click[1]))
    
    # Return the filtered clicks
    if filtered_clicks:
        return [click.dict() for click in filtered_clicks]
    else:
        raise HTTPException(status_code=404, detail="No clicks found")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)