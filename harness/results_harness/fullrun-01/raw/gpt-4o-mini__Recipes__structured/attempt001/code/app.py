from fastapi import FastAPI, HTTPException, Path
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
    id: Optional[str]
    title: str
    ingredients: List[str]
    instructions: str
    comments: List[dict] = []
    avgRating: Optional[float] = None

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Create the recipes table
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
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        ''')
    print("Database initialized.")

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/recipes", response_class=str)
async def get_recipes():
    with get_db_connection() as conn:
        recipes = conn.execute('SELECT id, title FROM recipes ORDER BY id DESC').fetchall()
        html_content = "<h1>Recipe Overview</h1><ul>"
        for recipe in recipes:
            html_content += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
        html_content += "</ul>"
        return html_content

@app.post("/recipes/upload", response_model=Recipe, status_code=201)
async def upload_recipe(recipe: Recipe):
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)
        ''', (recipe.title, ','.join(recipe.ingredients), recipe.instructions))
        recipe_id = cursor.lastrowid
        return {**recipe.dict(), "id": str(recipe_id)}

@app.get("/recipes/{recipeId}", response_class=str)
async def get_recipe(recipeId: str = Path(...)):
    with get_db_connection() as conn:
        recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipeId,)).fetchall()
        ratings = conn.execute('SELECT rating FROM ratings WHERE recipe_id = ?', (recipeId,)).fetchall()
        
        avg_rating = None
        if ratings:
            avg_rating = sum(r['rating'] for r in ratings) / len(ratings)

        html_content = f"<h1>{recipe['title']}</h1><p>{recipe['instructions']}</p><h2>Ingredients</h2><ul>"
        for ingredient in recipe['ingredients'].split(','):
            html_content += f"<li>{ingredient.strip()}</li>"
        html_content += "</ul><h2>Comments</h2><ul>"
        for comment in comments:
            html_content += f"<li>{comment['comment']}</li>"
        html_content += "</ul>"
        if avg_rating is not None:
            html_content += f"<h2>Average Rating: {avg_rating:.1f}</h2>"
        return html_content

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    with get_db_connection() as conn:
        if conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipeId, comment.comment))

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def rate_recipe(recipeId: str, rating: Rating):
    with get_db_connection() as conn:
        if conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        
        conn.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipeId, rating.rating))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)