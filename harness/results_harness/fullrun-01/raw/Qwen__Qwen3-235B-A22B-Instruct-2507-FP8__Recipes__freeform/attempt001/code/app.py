import sqlite3
import json
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Form, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.responses import JSONResponse
import os

# Initialize FastAPI app
app = FastAPI()

# Setup templates directory for HTML responses
templates = Jinja2Templates(directory="templates")

# Ensure templates directory exists
if not os.path.exists("templates"):
    os.makedirs("templates")

# Create the templates directory and basic HTML templates
index_template = """
<!DOCTYPE html>
<html>
<head><title>Recent and Top Recipes</title></head>
<body>
    <h1>Recent and Top Recipes</h1>
    <ul>
    {% for recipe in recipes %}
        <li><a href="/recipes/{{ recipe.id }}">{{ recipe.title }}</a></li>
    {% endfor %}
    </ul>
</body>
</html>
"""

detail_template = """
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
    <p>Average Rating: {{ "%.1f"|format(recipe.avgRating) if recipe.avgRating else "No ratings yet" }}</p>
    <h2>Comments</h2>
    <ul>
    {% for comment in recipe.comments %}
        <li>{{ comment.comment }}</li>
    {% endfor %}
    </ul>
    <h2>Add Comment</h2>
    <form method="post" action="/recipes/{{ recipe.id }}/comments">
        <textarea name="comment" required></textarea>
        <button type="submit">Add Comment</button>
    </form>
    <h2>Rate this Recipe</h2>
    <form method="post" action="/recipes/{{ recipe.id }}/ratings">
        <select name="rating" required>
            <option value="1">1 - Poor</option>
            <option value="2">2 - Fair</option>
            <option value="3">3 - Good</option>
            <option value="4">4 - Very Good</option>
            <option value="5">5 - Excellent</option>
        </select>
        <button type="submit">Submit Rating</button>
    </form>
</body>
</html>
"""

# Write templates to files
with open("templates/index.html", "w") as f:
    f.write(index_template)

with open("templates/detail.html", "w") as f:
    f.write(detail_template)

# Database initialization
def init_db():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    
    # Create recipes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            instructions TEXT NOT NULL,
            avg_rating REAL
        )
    ''')
    
    # Create comments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id TEXT NOT NULL,
            comment TEXT NOT NULL,
            FOREIGN KEY (recipe_id) REFERENCES recipes (id)
        )
    ''')
    
    # Create ratings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id TEXT NOT NULL,
            rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
            FOREIGN KEY (recipe_id) REFERENCES recipes (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Call init_db to ensure tables exist
init_db()

# Pydantic models for request and response
class RecipeCreate(BaseModel):
    title: str
    ingredients: List[str]
    instructions: str

class CommentCreate(BaseModel):
    comment: str

class RatingCreate(BaseModel):
    rating: int

# Helper function to get a recipe with all its data
def get_recipe_with_details(recipe_id: str):
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get the recipe
    cursor.execute('SELECT * FROM recipes WHERE id = ?', (recipe_id,))
    recipe = cursor.fetchone()
    
    if not recipe:
        conn.close()
        return None
    
    # Get comments
    cursor.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipe_id,))
    comments = [{"comment": row["comment"]} for row in cursor.fetchall()]
    
    # Get average rating
    cursor.execute('SELECT AVG(rating) as avg_rating FROM ratings WHERE recipe_id = ?', (recipe_id,))
    avg_rating_row = cursor.fetchone()
    avg_rating = round(avg_rating_row["avg_rating"], 1) if avg_rating_row["avg_rating"] else None
    
    conn.close()
    
    return {
        "id": recipe["id"],
        "title": recipe["title"],
        "ingredients": json.loads(recipe["ingredients"]),
        "instructions": recipe["instructions"],
        "comments": comments,
        "avgRating": avg_rating
    }

# API Endpoints
@app.get("/recipes", response_class=HTMLResponse)
def get_recipes(request: Request):
    try:
        conn = sqlite3.connect('db.sqlite3')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get recent recipes (by id, assuming sequential)
        cursor.execute('''
            SELECT id, title FROM recipes 
            ORDER BY id DESC LIMIT 10
        ''')
        recent_recipes = [{"id": row["id"], "title": row["title"]} for row in cursor.fetchall()]
        
        # Get top-rated recipes
        cursor.execute('''
            SELECT r.id, r.title, AVG(rt.rating) as avg_rating
            FROM recipes r
            JOIN ratings rt ON r.id = rt.recipe_id
            GROUP BY r.id, r.title
            ORDER BY avg_rating DESC
            LIMIT 10
        ''')
        top_recipes = [{"id": row["id"], "title": row["title"]} for row in cursor.fetchall()]
        
        # Combine recent and top recipes, removing duplicates
        all_recipes = []
        seen_ids = set()
        for recipe in recent_recipes + top_recipes:
            if recipe["id"] not in seen_ids:
                all_recipes.append(recipe)
                seen_ids.add(recipe["id"])
        
        conn.close()
        
        return templates.TemplateResponse("index.html", {
            "request": request,
            "recipes": all_recipes
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/upload", status_code=201)
def upload_recipe(recipe: RecipeCreate):
    if not recipe.title or not recipe.ingredients or not recipe.instructions:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    if len(recipe.ingredients) == 0:
        raise HTTPException(status_code=400, detail="Ingredients list cannot be empty")
    
    try:
        conn = sqlite3.connect('db.sqlite3')
        cursor = conn.cursor()
        
        # Generate a simple ID (in production, use UUID)
        cursor.execute('SELECT MAX(CAST(id AS INTEGER)) FROM recipes')
        max_id = cursor.fetchone()[0]
        new_id = str(int(max_id) + 1) if max_id else "1"
        
        # Insert the recipe
        cursor.execute('''
            INSERT INTO recipes (id, title, ingredients, instructions, avg_rating)
            VALUES (?, ?, ?, ?, ?)
        ''', (new_id, recipe.title, json.dumps(recipe.ingredients), recipe.instructions, None))
        
        conn.commit()
        conn.close()
        
        # Return the created recipe
        created_recipe = {
            "id": new_id,
            "title": recipe.title,
            "ingredients": recipe.ingredients,
            "instructions": recipe.instructions,
            "comments": [],
            "avgRating": None
        }
        
        return created_recipe
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Server error")

@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
def get_recipe(recipeId: str, request: Request):
    recipe = get_recipe_with_details(recipeId)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    return templates.TemplateResponse("detail.html", {
        "request": request,
        "recipe": recipe
    })

@app.post("/recipes/{recipeId}/comments", status_code=201)
def add_comment(recipeId: str, comment_data: CommentCreate):
    if not comment_data.comment or not comment_data.comment.strip():
        raise HTTPException(status_code=400, detail="Comment cannot be empty")
    
    # Check if recipe exists
    if not get_recipe_with_details(recipeId):
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    try:
        conn = sqlite3.connect('db.sqlite3')
        cursor = conn.cursor()
        
        # Insert the comment
        cursor.execute('''
            INSERT INTO comments (recipe_id, comment)
            VALUES (?, ?)
        ''', (recipeId, comment_data.comment.strip()))
        
        conn.commit()
        conn.close()
        
        return JSONResponse(content={"message": "Comment added successfully"})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Server error")

@app.post("/recipes/{recipeId}/ratings", status_code=201)
def add_rating(recipeId: str, rating_data: RatingCreate):
    if not (1 <= rating_data.rating <= 5):
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    # Check if recipe exists
    recipe = get_recipe_with_details(recipeId)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    try:
        conn = sqlite3.connect('db.sqlite3')
        cursor = conn.cursor()
        
        # Insert the rating
        cursor.execute('''
            INSERT INTO ratings (recipe_id, rating)
            VALUES (?, ?)
        ''', (recipeId, rating_data.rating))
        
        # Update the average rating in the recipes table
        cursor.execute('''
            UPDATE recipes 
            SET avg_rating = (SELECT AVG(rating) FROM ratings WHERE recipe_id = ?)
            WHERE id = ?
        ''', (recipeId, recipeId))
        
        conn.commit()
        conn.close()
        
        return JSONResponse(content={"message": "Rating added successfully"})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Server error")

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)