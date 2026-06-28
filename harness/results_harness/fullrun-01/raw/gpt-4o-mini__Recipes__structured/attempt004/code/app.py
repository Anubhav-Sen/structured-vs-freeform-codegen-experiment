from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, conlist
from fastapi.responses import HTMLResponse
import sqlite3
import json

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
    ingredients: conlist(str, min_items=1)
    instructions: str
    comments: list = []
    avgRating: float = 0.0

class RecipeUpload(BaseModel):
    title: str
    ingredients: conlist(str, min_items=1)
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Create the recipes table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS recipes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id TEXT NOT NULL,
                comment TEXT NOT NULL,
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        ''')
        conn.commit()

init_db()

@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    with get_db_connection() as conn:
        recipes = conn.execute('SELECT * FROM recipes').fetchall()
        recipe_list = "<ul>"
        for recipe in recipes:
            recipe_list += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
        recipe_list += "</ul>"
        return f"<h1>Recipe Overview</h1>{recipe_list}"

@app.post("/recipes/upload", response_model=Recipe, status_code=201)
async def upload_recipe(recipe: RecipeUpload):
    recipe_id = str(hash(recipe.title))  # Simple hash for unique ID
    with get_db_connection() as conn:
        conn.execute('INSERT INTO recipes (id, title, ingredients, instructions) VALUES (?, ?, ?, ?)',
                     (recipe_id, recipe.title, json.dumps(recipe.ingredients), recipe.instructions))
        conn.commit()
    return Recipe(id=recipe_id, title=recipe.title, ingredients=recipe.ingredients, instructions=recipe.instructions)

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str = Path(...)):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
        ratings = conn.execute('SELECT rating FROM ratings WHERE recipe_id = ?', (recipeId,)).fetchall()
        
        avg_rating = (sum(r['rating'] for r in ratings) / len(ratings)) if ratings else 0.0
        comments_list = "<ul>" + "".join(f"<li>{c['comment']}</li>" for c in comments) + "</ul>"
        
        return f"<h1>{recipe['title']}</h1><p>Ingredients: {json.loads(recipe['ingredients'])}</p><p>Instructions: {recipe['instructions']}</p><h2>Comments</h2>{comments_list}<h2>Average Rating: {avg_rating:.1f}</h2>"

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    with get_db_connection() as conn:
        if conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
        conn.commit()

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def rate_recipe(recipeId: str, rating: Rating):
    with get_db_connection() as conn:
        if conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        conn.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
        conn.commit()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)