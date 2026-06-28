from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import json

app = FastAPI()

# Database setup
def init_db():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            instructions TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER,
            comment TEXT NOT NULL,
            FOREIGN KEY (recipe_id) REFERENCES recipes (id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER,
            rating INTEGER CHECK(rating >= 1 AND rating <= 5),
            FOREIGN KEY (recipe_id) REFERENCES recipes (id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Pydantic models
class Recipe(BaseModel):
    title: str
    ingredients: list[str]
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Helper functions
def get_recipe_by_id(recipe_id: int):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM recipes WHERE id = ?', (recipe_id,))
    recipe = cursor.fetchone()
    conn.close()
    return recipe

def get_comments_by_recipe_id(recipe_id: int):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipe_id,))
    comments = cursor.fetchall()
    conn.close()
    return [comment[0] for comment in comments]

def get_average_rating(recipe_id: int):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT AVG(rating) FROM ratings WHERE recipe_id = ?', (recipe_id,))
    avg_rating = cursor.fetchone()[0]
    conn.close()
    return round(avg_rating, 1) if avg_rating is not None else None

# Routes
@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT id, title FROM recipes ORDER BY id DESC')
    recipes = cursor.fetchall()
    conn.close()
    
    html_content = "<h1>Recipe Overview</h1><ul>"
    for recipe in recipes:
        html_content += f"<li><a href='/recipes/{recipe[0]}'>{recipe[1]}</a></li>"
    html_content += "</ul>"
    
    return HTMLResponse(content=html_content)

@app.post("/recipes/upload", response_model=Recipe, status_code=201)
async def upload_recipe(recipe: Recipe):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)',
                   (recipe.title, json.dumps(recipe.ingredients), recipe.instructions))
    conn.commit()
    recipe_id = cursor.lastrowid
    conn.close()
    return {"id": recipe_id}

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: int = Path(..., title="The ID of the recipe to retrieve")):
    recipe = get_recipe_by_id(recipeId)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    ingredients = json.loads(recipe[2])
    comments = get_comments_by_recipe_id(recipeId)
    avg_rating = get_average_rating(recipeId)
    
    html_content = f"<h1>{recipe[1]}</h1><h2>Ingredients:</h2><ul>"
    for ingredient in ingredients:
        html_content += f"<li>{ingredient}</li>"
    html_content += "</ul><h2>Instructions:</h2><p>{recipe[3]}</p><h2>Comments:</h2><ul>"
    for comment in comments:
        html_content += f"<li>{comment}</li>"
    html_content += "</ul>"
    if avg_rating is not None:
        html_content += f"<h2>Average Rating: {avg_rating}</h2>"
    
    return HTMLResponse(content=html_content)

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: int, comment: Comment):
    if get_recipe_by_id(recipeId) is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
    conn.commit()
    conn.close()

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def rate_recipe(recipeId: int, rating: Rating):
    if get_recipe_by_id(recipeId) is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
    conn.commit()
    conn.close()

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)