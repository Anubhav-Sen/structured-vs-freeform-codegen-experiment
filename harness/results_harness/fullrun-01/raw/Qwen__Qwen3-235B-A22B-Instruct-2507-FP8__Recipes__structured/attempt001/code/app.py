import sqlite3
import json
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from jinja2 import Template
import os

# Initialize FastAPI app
app = FastAPI()

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create recipes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL,
                avg_rating REAL
            )
        """)
        # Create comments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id TEXT NOT NULL,
                comment TEXT NOT NULL,
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        """)
        # Create ratings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                FOREIGN KEY (recipe_id) REFERENCES recipes (id)
            )
        """)
        conn.commit()

# Pydantic models
class RecipeCreate(BaseModel):
    title: str
    ingredients: List[str]
    instructions: str

class CommentCreate(BaseModel):
    comment: str

class RatingCreate(BaseModel):
    rating: int

class Comment(BaseModel):
    comment: str

class Recipe(BaseModel):
    id: str
    title: str
    ingredients: List[str]
    instructions: str
    comments: List[Comment]
    avgRating: Optional[float] = None

# HTML Templates
RECIPES_OVERVIEW_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head><title>Recipe Overview</title></head>
<body>
<h1>Recent and Top-Rated Recipes</h1>
<ul>
{% for recipe in recipes %}
    <li><a href="/recipes/{{ recipe.id }}">{{ recipe.title }}</a></li>
{% endfor %}
</ul>
</body>
</html>
""")

RECIPE_DETAIL_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head><title>{{ recipe.title }}</title></head>
<body>
<h1>{{ recipe.title }}</h1>
<h2>Ingredients</h2>
<ul>
{% for ingredient in recipe.ingredients %}
    <li>{{ ingredient }}</li>
{% endfor %}
</ul>
<h2>Instructions</h2>
<p>{{ recipe.instructions }}</p>
<h2>Rating</h2>
<p>Average Rating: {{ "%.1f"|format(recipe.avgRating) if recipe.avgRating else "Not rated yet" }}/5</p>
<h2>Comments</h2>
<ul>
{% for comment in recipe.comments %}
    <li>{{ comment.comment }}</li>
{% endfor %}
</ul>
</body>
</html>
""")

# Helper functions
def get_recipe_by_id(recipe_id: str) -> Optional[Recipe]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get recipe
        cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,))
        row = cursor.fetchone()
        if not row:
            return None
            
        # Get comments
        cursor.execute("SELECT comment FROM comments WHERE recipe_id = ?", (recipe_id,))
        comments = [Comment(comment=r["comment"]) for r in cursor.fetchall()]
        
        # Get average rating
        cursor.execute("SELECT AVG(rating) FROM ratings WHERE recipe_id = ?", (recipe_id,))
        avg_rating_row = cursor.fetchone()
        avg_rating = round(float(avg_rating_row[0]), 1) if avg_rating_row[0] is not None else None
        
        return Recipe(
            id=row["id"],
            title=row["title"],
            ingredients=json.loads(row["ingredients"]),
            instructions=row["instructions"],
            comments=comments,
            avgRating=avg_rating
        )

def generate_recipe_id() -> str:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM recipes")
        count = cursor.fetchone()[0]
        return str(count + 1)

# Routes
@app.get("/recipes", response_class=HTMLResponse)
def get_recipes_overview():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get all recipes for overview (just id and title)
            cursor.execute("SELECT id, title FROM recipes ORDER BY id DESC")
            recipes = [{"id": row["id"], "title": row["title"]} for row in cursor.fetchall()]
            
            return RECIPES_OVERVIEW_TEMPLATE.render(recipes=recipes)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/upload", status_code=201)
def upload_recipe(recipe: RecipeCreate):
    if not recipe.title or not recipe.ingredients or not recipe.instructions:
        raise HTTPException(status_code=400, detail="Invalid input")
        
    recipe_id = generate_recipe_id()
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO recipes (id, title, ingredients, instructions, avg_rating) VALUES (?, ?, ?, ?, ?)",
                (recipe_id, recipe.title, json.dumps(recipe.ingredients), recipe.instructions, None)
            )
            conn.commit()
            
        # Return the created recipe
        created_recipe = Recipe(
            id=recipe_id,
            title=recipe.title,
            ingredients=recipe.ingredients,
            instructions=recipe.instructions,
            comments=[],
            avgRating=None
        )
        return created_recipe
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
def get_recipe(recipeId: str):
    recipe = get_recipe_by_id(recipeId)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    return RECIPE_DETAIL_TEMPLATE.render(recipe=recipe)

@app.post("/recipes/{recipeId}/comments", status_code=201)
def add_comment(recipeId: str, comment_data: CommentCreate):
    if not comment_data.comment:
        raise HTTPException(status_code=400, detail="Invalid input")
        
    # Check if recipe exists
    if not get_recipe_by_id(recipeId):
        raise HTTPException(status_code=404, detail="Recipe not found")
        
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO comments (recipe_id, comment) VALUES (?, ?)",
                (recipeId, comment_data.comment)
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

@app.post("/recipes/{recipeId}/ratings", status_code=201)
def rate_recipe(recipeId: str, rating_data: RatingCreate):
    if not (1 <= rating_data.rating <= 5):
        raise HTTPException(status_code=400, detail="Invalid input")
        
    # Check if recipe exists
    if not get_recipe_by_id(recipeId):
        raise HTTPException(status_code=404, detail="Recipe not found")
        
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)",
                (recipeId, rating_data.rating)
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

# Initialize database and start server
if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)