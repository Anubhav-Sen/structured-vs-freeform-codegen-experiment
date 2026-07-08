from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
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
    ingredients: List[str]
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Routes
@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    conn = get_db_connection()
    recipes = conn.execute('SELECT * FROM recipes ORDER BY created_at DESC').fetchall()
    conn.close()
    
    html_content = "<h1>Recipe Overview</h1><ul>"
    for recipe in recipes:
        html_content += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
    html_content += "</ul>"
    
    return HTMLResponse(content=html_content)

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

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
    conn.close()
    
    comments_list = [dict(comment=row['comment']) for row in comments]
    avg_rating = conn.execute('SELECT AVG(rating) as avg FROM ratings WHERE recipe_id = ?', (recipeId,)).fetchone()
    avg_rating_value = round(avg_rating['avg'], 1) if avg_rating['avg'] is not None else None
    
    html_content = f"<h1>{recipe['title']}</h1><ul>"
    for ingredient in recipe['ingredients'].split(','):
        html_content += f"<li>{ingredient.strip()}</li>"
    html_content += f"</ul><p>{recipe['instructions']}</p><h2>Comments</h2><ul>"
    for comment in comments_list:
        html_content += f"<li>{comment['comment']}</li>"
    html_content += "</ul>"
    if avg_rating_value is not None:
        html_content += f"<p>Average Rating: {avg_rating_value}</p>"
    
    return HTMLResponse(content=html_content)

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
    conn.commit()
    conn.close()

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def rate_recipe(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Invalid rating")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
    conn.commit()
    conn.close()

# Create tables if they do not exist
def init_db():
    conn = get_db_connection()
    conn.execute('CREATE TABLE IF NOT EXISTS recipes (id INTEGER PRIMARY KEY, title TEXT, ingredients TEXT, instructions TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    conn.execute('CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, recipe_id INTEGER, comment TEXT, FOREIGN KEY(recipe_id) REFERENCES recipes(id))')
    conn.execute('CREATE TABLE IF NOT EXISTS ratings (id INTEGER PRIMARY KEY, recipe_id INTEGER, rating INTEGER, FOREIGN KEY(recipe_id) REFERENCES recipes(id))')
    conn.close()

if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)