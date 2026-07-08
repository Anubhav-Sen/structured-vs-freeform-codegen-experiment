from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import json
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

class RecipeResponse(BaseModel):
    id: str
    title: str
    ingredients: list[str]
    instructions: str
    comments: list[dict]
    avgRating: Optional[float]

# Create tables
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL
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
    conn.commit()

init_db()

@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    with get_db_connection() as conn:
        recipes = conn.execute('SELECT id, title FROM recipes ORDER BY id DESC LIMIT 10').fetchall()
        if not recipes:
            return "<h1>No recipes available</h1>"
        html_content = "<h1>Recipes</h1><ul>"
        for recipe in recipes:
            html_content += f'<li><a href="/recipes/{recipe["id"]}">{recipe["title"]}</a></li>'
        html_content += "</ul>"
        return html_content

@app.post("/recipes/upload", response_model=RecipeResponse)
async def upload_recipe(recipe: Recipe):
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)
        ''', (recipe.title, json.dumps(recipe.ingredients), recipe.instructions))
        recipe_id = cursor.lastrowid
        conn.commit()
    return RecipeResponse(
        id=str(recipe_id),
        title=recipe.title,
        ingredients=recipe.ingredients,
        instructions=recipe.instructions,
        comments=[],
        avgRating=None
    )

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
        ratings = conn.execute('SELECT rating FROM ratings WHERE recipe_id = ?', (recipeId,)).fetchall()
        
        avg_rating = None
        if ratings:
            avg_rating = round(sum(rating['rating'] for rating in ratings) / len(ratings), 1)

        html_content = f"<h1>{recipe['title']}</h1><h2>Ingredients</h2><ul>"
        ingredients = json.loads(recipe['ingredients'])
        for ingredient in ingredients:
            html_content += f"<li>{ingredient}</li>"
        html_content += "</ul><h2>Instructions</h2><p>{recipe['instructions']}</p><h2>Comments</h2><ul>"
        for comment in comments:
            html_content += f"<li>{comment['comment']}</li>"
        html_content += "</ul>"
        if avg_rating is not None:
            html_content += f"<h2>Average Rating: {avg_rating}</h2>"
        return html_content

@app.post("/recipes/{recipeId}/comments")
async def add_comment(recipeId: str, comment: Comment):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))
        conn.commit()
    return {"message": "Comment added successfully"}

@app.post("/recipes/{recipeId}/ratings")
async def add_rating(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        conn.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))
        conn.commit()
    return {"message": "Rating added successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)