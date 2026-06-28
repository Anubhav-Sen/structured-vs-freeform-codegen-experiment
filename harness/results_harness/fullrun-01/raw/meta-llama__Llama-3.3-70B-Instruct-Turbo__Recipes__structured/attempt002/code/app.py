import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the recipes table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        ingredients TEXT NOT NULL,
        instructions TEXT NOT NULL
    )
''')

# Create the comments table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER NOT NULL,
        comment TEXT NOT NULL,
        FOREIGN KEY (recipe_id) REFERENCES recipes (id)
    )
''')

# Create the ratings table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS ratings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER NOT NULL,
        rating INTEGER NOT NULL,
        FOREIGN KEY (recipe_id) REFERENCES recipes (id)
    )
''')

# Commit the changes
conn.commit()

# Define a Pydantic model for the recipe
class Recipe(BaseModel):
    id: int
    title: str
    ingredients: List[str]
    instructions: str
    comments: Optional[List[str]] = None
    avgRating: Optional[float] = None

# Define a Pydantic model for the comment
class Comment(BaseModel):
    comment: str

# Define a Pydantic model for the rating
class Rating(BaseModel):
    rating: int

# Define a route to get an overview of recipes
@app.get("/recipes")
async def get_recipes():
    cursor.execute("SELECT id, title FROM recipes")
    recipes = cursor.fetchall()
    html = "<html><body>"
    for recipe in recipes:
        html += f"<h2><a href='/recipes/{recipe[0]}'>{recipe[1]}</a></h2>"
    html += "</body></html>"
    return html

# Define a route to upload a new recipe
@app.post("/recipes/upload")
async def upload_recipe(recipe: Recipe):
    cursor.execute("INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)",
                   (recipe.title, str(recipe.ingredients), recipe.instructions))
    conn.commit()
    return {"id": cursor.lastrowid, "title": recipe.title, "ingredients": recipe.ingredients, "instructions": recipe.instructions}

# Define a route to get a recipe by its ID
@app.get("/recipes/{recipeId}")
async def get_recipe(recipeId: int):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    cursor.execute("SELECT comment FROM comments WHERE recipe_id = ?", (recipeId,))
    comments = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT rating FROM ratings WHERE recipe_id = ?", (recipeId,))
    ratings = [row[0] for row in cursor.fetchall()]
    avgRating = sum(ratings) / len(ratings) if ratings else None
    html = f"<html><body><h1>{recipe[1]}</h1><p>Ingredients: {recipe[2]}</p><p>Instructions: {recipe[3]}</p><h2>Comments:</h2><ul>"
    for comment in comments:
        html += f"<li>{comment}</li>"
    html += f"</ul><p>Rating: {avgRating}</p></body></html>"
    return html

# Define a route to add a comment to a recipe
@app.post("/recipes/{recipeId}/comments")
async def add_comment(recipeId: int, comment: Comment):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    cursor.execute("INSERT INTO comments (recipe_id, comment) VALUES (?, ?)", (recipeId, comment.comment))
    conn.commit()
    return {"message": "Comment added successfully"}

# Define a route to rate a recipe
@app.post("/recipes/{recipeId}/ratings")
async def rate_recipe(recipeId: int, rating: Rating):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Invalid rating")
    cursor.execute("INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)", (recipeId, rating.rating))
    conn.commit()
    return {"message": "Rating added successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)