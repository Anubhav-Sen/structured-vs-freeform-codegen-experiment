from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, conlist
import sqlite3
from typing import List, Optional

app = FastAPI()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models
class Recipe(BaseModel):
    id: str
    title: str
    ingredients: List[str]
    instructions: str
    comments: List[dict] = []
    avgRating: Optional[float] = None

class RecipeUpload(BaseModel):
    title: str
    ingredients: conlist(str, min_length=1)
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# API Endpoints
@app.get("/recipes", response_class=str)
async def get_recipes():
    conn = get_db_connection()
    recipes = conn.execute('SELECT id, title FROM recipes').fetchall()
    conn.close()
    
    html_content = "<h1>Recipe Overview</h1><ul>"
    for recipe in recipes:
        html_content += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
    html_content += "</ul>"
    
    return html_content

@app.post("/recipes/upload", response_model=Recipe, status_code=201)
async def upload_recipe(recipe: RecipeUpload):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)',
                   (recipe.title, ','.join(recipe.ingredients), recipe.instructions))
    recipe_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return Recipe(id=str(recipe_id), title=recipe.title, ingredients=recipe.ingredients, instructions=recipe.instructions)

@app.get("/recipes/{recipeId}", response_class=str)
async def get_recipe(recipeId: str = Path(...)):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
    conn.close()
    
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    html_content = f"<h1>{recipe['title']}</h1><p>Ingredients: {recipe['ingredients']}</p><p>Instructions: {recipe['instructions']}</p>"
    return html_content

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
    conn.commit()
    conn.close()
    
    return {"message": "Comment added successfully"}

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def rate_recipe(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Invalid rating")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
    conn.commit()
    conn.close()
    
    return {"message": "Rating added successfully"}

# Create tables if they do not exist
def init_db():
    conn = get_db_connection()
    conn.execute('CREATE TABLE IF NOT EXISTS recipes (id INTEGER PRIMARY KEY, title TEXT, ingredients TEXT, instructions TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, recipe_id INTEGER, comment TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS ratings (id INTEGER PRIMARY KEY, recipe_id INTEGER, rating INTEGER)')
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)