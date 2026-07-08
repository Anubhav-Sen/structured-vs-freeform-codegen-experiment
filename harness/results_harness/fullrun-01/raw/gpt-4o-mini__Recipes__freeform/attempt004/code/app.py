from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, conlist
import sqlite3
from typing import List, Optional

app = FastAPI()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Models
class Recipe(BaseModel):
    title: str
    ingredients: conlist(str, min_items=1)
    instructions: str

class RecipeInDB(Recipe):
    id: int
    comments: List[dict] = []
    avgRating: Optional[float] = None

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Create tables
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL,
                avgRating REAL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id INTEGER,
                comment TEXT NOT NULL,
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        ''')
        conn.commit()

init_db()

# API Endpoints
@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    try:
        with get_db_connection() as conn:
            recipes = conn.execute('SELECT id, title FROM recipes ORDER BY id DESC').fetchall()
            html_content = "<h1>Recipes</h1><ul>"
            for recipe in recipes:
                html_content += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
            html_content += "</ul>"
            return HTMLResponse(content=html_content)
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/upload", response_model=RecipeInDB)
async def upload_recipe(recipe: Recipe):
    try:
        with get_db_connection() as conn:
            cursor = conn.execute('''
                INSERT INTO recipes (title, ingredients, instructions)
                VALUES (?, ?, ?)
            ''', (recipe.title, ','.join(recipe.ingredients), recipe.instructions))
            recipe_id = cursor.lastrowid
            return RecipeInDB(id=recipe_id, title=recipe.title, ingredients=recipe.ingredients, instructions=recipe.instructions)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: int):
    try:
        with get_db_connection() as conn:
            recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
            if recipe is None:
                raise HTTPException(status_code=404, detail="Recipe not found")
            comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
            comments_list = [{"comment": comment["comment"]} for comment in comments]
            html_content = f"<h1>{recipe['title']}</h1><p>{recipe['instructions']}</p><h2>Comments</h2><ul>"
            for comment in comments_list:
                html_content += f"<li>{comment['comment']}</li>"
            html_content += "</ul>"
            return HTMLResponse(content=html_content)
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/{recipeId}/comments", response_model=dict)
async def add_comment(recipeId: int, comment: Comment):
    try:
        with get_db_connection() as conn:
            recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
            if recipe is None:
                raise HTTPException(status_code=404, detail="Recipe not found")
            conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
            return {"message": "Comment added successfully"}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.post("/recipes/{recipeId}/ratings", response_model=dict)
async def add_rating(recipeId: int, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    try:
        with get_db_connection() as conn:
            recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
            if recipe is None:
                raise HTTPException(status_code=404, detail="Recipe not found")
            current_avg = recipe['avgRating'] if recipe['avgRating'] is not None else 0
            new_avg = (current_avg + rating.rating) / 2
            conn.execute('UPDATE recipes SET avgRating = ? WHERE id = ?', (new_avg, recipeId))
            return {"message": "Rating added successfully"}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)