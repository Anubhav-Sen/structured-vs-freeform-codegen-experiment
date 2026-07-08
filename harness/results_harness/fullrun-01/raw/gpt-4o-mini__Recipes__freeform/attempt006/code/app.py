from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, conlist
import sqlite3
from typing import List, Optional
import uuid

app = FastAPI()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models
class Recipe(BaseModel):
    title: str
    ingredients: List[str]
    instructions: str

class RecipeInDB(Recipe):
    id: str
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
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL,
                comments TEXT NOT NULL,
                ratings TEXT NOT NULL
            )
        ''')
init_db()

# Helper functions
def serialize_recipe(recipe_row):
    comments = recipe_row['comments'] if recipe_row['comments'] else '[]'
    ratings = recipe_row['ratings'] if recipe_row['ratings'] else '[]'
    return RecipeInDB(
        id=recipe_row['id'],
        title=recipe_row['title'],
        ingredients=recipe_row['ingredients'].split(','),
        instructions=recipe_row['instructions'],
        comments=[{"comment": c} for c in eval(comments)],
        avgRating=calculate_avg_rating(eval(ratings))
    )

def calculate_avg_rating(ratings):
    if not ratings:
        return None
    return round(sum(ratings) / len(ratings), 1)

# API Endpoints
@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    with get_db_connection() as conn:
        recipes = conn.execute('SELECT * FROM recipes ORDER BY id DESC').fetchall()
        recipe_list = ''.join(f'<li><a href="/recipes/{recipe["id"]}">{recipe["title"]}</a></li>' for recipe in recipes)
        return f"<html><body><h1>Recipes</h1><ul>{recipe_list}</ul></body></html>"

@app.post("/recipes/upload", response_model=RecipeInDB)
async def upload_recipe(recipe: Recipe):
    recipe_id = str(uuid.uuid4())
    with get_db_connection() as conn:
        conn.execute('INSERT INTO recipes (id, title, ingredients, instructions, comments, ratings) VALUES (?, ?, ?, ?, ?, ?)',
                     (recipe_id, recipe.title, ','.join(recipe.ingredients), recipe.instructions, '[]', '[]'))
        conn.commit()
    return RecipeInDB(id=recipe_id, title=recipe.title, ingredients=recipe.ingredients, instructions=recipe.instructions)

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def get_recipe(recipeId: str):
    with get_db_connection() as conn:
        recipe_row = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe_row is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        recipe = serialize_recipe(recipe_row)
        comments_html = ''.join(f'<li>{comment["comment"]}</li>' for comment in recipe.comments)
        return f"<html><body><h1>{recipe.title}</h1><p>Ingredients: {', '.join(recipe.ingredients)}</p><p>Instructions: {recipe.instructions}</p><p>Average Rating: {recipe.avgRating}</p><h2>Comments</h2><ul>{comments_html}</ul></body></html>"

@app.post("/recipes/{recipeId}/comments", status_code=201)
async def add_comment(recipeId: str, comment: Comment):
    with get_db_connection() as conn:
        recipe_row = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe_row is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        comments = eval(recipe_row['comments'])
        comments.append(comment.comment)
        conn.execute('UPDATE recipes SET comments = ? WHERE id = ?', (str(comments), recipeId))
        conn.commit()

@app.post("/recipes/{recipeId}/ratings", status_code=201)
async def add_rating(recipeId: str, rating: Rating):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    with get_db_connection() as conn:
        recipe_row = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipeId,)).fetchone()
        if recipe_row is None:
            raise HTTPException(status_code=404, detail="Recipe not found")
        ratings = eval(recipe_row['ratings'])
        ratings.append(rating.rating)
        conn.execute('UPDATE recipes SET ratings = ? WHERE id = ?', (str(ratings), recipeId))
        conn.commit()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)