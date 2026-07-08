from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, conlist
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
            instructions TEXT NOT NULL,
            comments TEXT NOT NULL DEFAULT '[]',
            ratings TEXT NOT NULL DEFAULT '[]'
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Pydantic models
class RecipeCreate(BaseModel):
    title: str
    ingredients: conlist(str, min_length=1)
    instructions: str

class CommentCreate(BaseModel):
    comment: str

class RatingCreate(BaseModel):
    rating: int

# Helper functions
def get_recipes():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT id, title FROM recipes')
    recipes = cursor.fetchall()
    conn.close()
    return recipes

def get_recipe_by_id(recipe_id):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM recipes WHERE id = ?', (recipe_id,))
    recipe = cursor.fetchone()
    conn.close()
    return recipe

def add_recipe(recipe):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)',
                   (recipe.title, json.dumps(recipe.ingredients), recipe.instructions))
    conn.commit()
    recipe_id = cursor.lastrowid
    conn.close()
    return recipe_id

def add_comment(recipe_id, comment):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    recipe = get_recipe_by_id(recipe_id)
    if recipe is None:
        conn.close()
        return None
    comments = json.loads(recipe[4])
    comments.append(comment.comment)
    cursor.execute('UPDATE recipes SET comments = ? WHERE id = ?', (json.dumps(comments), recipe_id))
    conn.commit()
    conn.close()

def add_rating(recipe_id, rating):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    recipe = get_recipe_by_id(recipe_id)
    if recipe is None:
        conn.close()
        return None
    ratings = json.loads(recipe[5])
    ratings.append(rating.rating)
    cursor.execute('UPDATE recipes SET ratings = ? WHERE id = ?', (json.dumps(ratings), recipe_id))
    conn.commit()
    conn.close()

# API Endpoints
@app.get("/recipes", response_class=HTMLResponse)
async def read_recipes():
    try:
        recipes = get_recipes()
        html_content = "<h1>Recipes</h1><ul>"
        for recipe in recipes:
            html_content += f"<li><a href='/recipes/{recipe[0]}'>{recipe[1]}</a></li>"
        html_content += "</ul>"
        return HTMLResponse(content=html_content)
    except Exception:
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.post("/recipes/upload", response_model=dict)
async def upload_recipe(recipe: RecipeCreate):
    recipe_id = add_recipe(recipe)
    return {
        "id": recipe_id,
        "title": recipe.title,
        "ingredients": recipe.ingredients,
        "instructions": recipe.instructions,
        "comments": [],
        "avgRating": None
    }

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def read_recipe(recipeId: int):
    recipe = get_recipe_by_id(recipeId)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    comments = json.loads(recipe[4])
    ratings = json.loads(recipe[5])
    avg_rating = sum(ratings) / len(ratings) if ratings else None
    html_content = f"<h1>{recipe[1]}</h1><p>{recipe[3]}</p><h2>Ingredients</h2><ul>"
    for ingredient in json.loads(recipe[2]):
        html_content += f"<li>{ingredient}</li>"
    html_content += "</ul><h2>Comments</h2><ul>"
    for comment in comments:
        html_content += f"<li>{comment}</li>"
    html_content += "</ul><h2>Average Rating</h2><p>{avg_rating}</p>"
    return HTMLResponse(content=html_content)

@app.post("/recipes/{recipeId}/comments", response_model=dict)
async def post_comment(recipeId: int, comment: CommentCreate):
    if add_comment(recipeId, comment) is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"message": "Comment added successfully"}

@app.post("/recipes/{recipeId}/ratings", response_model=dict)
async def post_rating(recipeId: int, rating: RatingCreate):
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    if add_rating(recipeId, rating) is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"message": "Rating added successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)