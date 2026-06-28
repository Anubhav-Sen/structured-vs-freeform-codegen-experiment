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
    id: str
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
        conn.execute('''
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id INTEGER,
                rating INTEGER CHECK(rating >= 1 AND rating <= 5),
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        ''')
    conn.close()

init_db()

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

@app.post("/recipes/upload", response_model=RecipeInDB, status_code=201)
async def upload_recipe(recipe: Recipe):
    try:
        with get_db_connection() as conn:
            cursor = conn.execute('''
                INSERT INTO recipes (title, ingredients, instructions)
                VALUES (?, ?, ?)
            ''', (recipe.title, ','.join(recipe.ingredients), recipe.instructions))
            recipe_id = cursor.lastrowid
            return RecipeInDB(id=str(recipe_id), **recipe.dict())
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str):
    try:
        with get_db_connection() as conn:
            recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
            if recipe is None:
                raise HTTPException(status_code=404, detail="Recipe not found")
            comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
            comments_list = [dict(comment=row['comment']) for row in comments]
            html_content = f"<h1>{recipe['title']}</h1><p>{recipe['instructions']}</p><h2>Comments</h2><ul>"
            for comment in comments_list:
                html_content += f"<li>{comment['comment']}</li>"
            html_content += "</ul>"
            return HTMLResponse(content=html_content)
    except Exception:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    try:
        with get_db_connection() as conn:
            conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
            return {"message": "Comment added"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=404, detail="Recipe not found")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def add_rating(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    try:
        with get_db_connection() as conn:
            conn.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
            return {"message": "Rating added"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=404, detail="Recipe not found")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)