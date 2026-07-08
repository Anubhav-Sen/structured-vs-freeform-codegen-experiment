from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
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
    title: str
    ingredients: list[str]
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Create tables if they don't exist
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

@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    with get_db_connection() as conn:
        recipes = conn.execute('SELECT id, title FROM recipes ORDER BY id DESC LIMIT 10').fetchall()
        if not recipes:
            return HTMLResponse("<h1>No recipes available</h1>")
        recipe_list = "".join(f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>" for recipe in recipes)
        return HTMLResponse(f"<h1>Recent Recipes</h1><ul>{recipe_list}</ul>")

@app.post("/recipes/upload", response_model=Recipe, status_code=201)
async def upload_recipe(recipe: Recipe):
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO recipes (title, ingredients, instructions, avgRating)
            VALUES (?, ?, ?, ?)
        ''', (recipe.title, ','.join(recipe.ingredients), recipe.instructions, None))
        conn.commit()
        recipe_id = cursor.lastrowid
        return {**recipe.dict(), "id": str(recipe_id), "comments": [], "avgRating": None}

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
        comments_list = "".join(f"<li>{comment['comment']}</li>" for comment in comments)
        avg_rating = recipe['avgRating'] if recipe['avgRating'] is not None else "No ratings yet"
        
        ingredients = recipe['ingredients'].split(',')
        ingredients_list = "".join(f"<li>{ingredient.strip()}</li>" for ingredient in ingredients)
        
        return HTMLResponse(f"""
            <h1>{recipe['title']}</h1>
            <h2>Ingredients</h2>
            <ul>{ingredients_list}</ul>
            <h2>Instructions</h2>
            <p>{recipe['instructions']}</p>
            <h2>Comments</h2>
            <ul>{comments_list}</ul>
            <h2>Average Rating: {avg_rating}</h2>
        """)

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
        conn.commit()
        return {"message": "Comment added"}

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def add_rating(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        # Update average rating
        current_avg = recipe['avgRating'] if recipe['avgRating'] is not None else 0
        new_avg = (current_avg + rating.rating) / 2 if current_avg else rating.rating
        conn.execute('UPDATE recipes SET avgRating = ? WHERE id = ?', (new_avg, recipeId))
        conn.commit()
        return {"message": "Rating added"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)