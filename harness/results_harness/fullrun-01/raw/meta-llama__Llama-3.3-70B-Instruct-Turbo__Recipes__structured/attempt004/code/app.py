import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI()

# Connect to SQLite database. It will be created if it doesn't exist.
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS recipes
             (id INTEGER PRIMARY KEY AUTOINCREMENT, title text, ingredients text, instructions text)''')

c.execute('''CREATE TABLE IF NOT EXISTS comments
             (id INTEGER PRIMARY KEY AUTOINCREMENT, recipe_id INTEGER, comment text, FOREIGN KEY (recipe_id) REFERENCES recipes (id))''')

c.execute('''CREATE TABLE IF NOT EXISTS ratings
             (id INTEGER PRIMARY KEY AUTOINCREMENT, recipe_id INTEGER, rating INTEGER, FOREIGN KEY (recipe_id) REFERENCES recipes (id))''')

conn.commit()

class Recipe(BaseModel):
    id: int
    title: str
    ingredients: List[str]
    instructions: str
    comments: Optional[List[str]] = None
    avgRating: Optional[float] = None

class RecipeUpload(BaseModel):
    title: str
    ingredients: List[str]
    instructions: str

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Get an overview of recipes
@app.get("/recipes")
def get_recipes():
    c.execute("SELECT id, title FROM recipes ORDER BY id DESC")
    recipes = c.fetchall()
    html = "<h1>Recipes</h1><ul>"
    for recipe in recipes:
        html += f"<li><a href='/recipes/{recipe[0]}'>{recipe[1]}</a></li>"
    html += "</ul>"
    return html

# Upload a new recipe
@app.post("/recipes/upload", status_code=201)
def upload_recipe(recipe: RecipeUpload):
    c.execute("INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)",
              (recipe.title, str(recipe.ingredients), recipe.instructions))
    conn.commit()
    c.execute("SELECT id FROM recipes WHERE title = ? AND ingredients = ? AND instructions = ?",
              (recipe.title, str(recipe.ingredients), recipe.instructions))
    recipe_id = c.fetchone()[0]
    return {"id": recipe_id}

# Get a recipe
@app.get("/recipes/{recipeId}")
def get_recipe(recipeId: int):
    c.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = c.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    c.execute("SELECT comment FROM comments WHERE recipe_id = ?", (recipeId,))
    comments = [row[0] for row in c.fetchall()]
    c.execute("SELECT rating FROM ratings WHERE recipe_id = ?", (recipeId,))
    ratings = [row[0] for row in c.fetchall()]
    avgRating = sum(ratings) / len(ratings) if ratings else None
    html = f"<h1>{recipe[1]}</h1><ul>"
    for ingredient in eval(recipe[2]):
        html += f"<li>{ingredient}</li>"
    html += f"</ul><p>{recipe[3]}</p><h2>Comments</h2><ul>"
    for comment in comments:
        html += f"<li>{comment}</li>"
    html += f"</ul><p>Average Rating: {avgRating:.1f} if ratings else None</p>"
    return html

# Add a comment to a recipe
@app.post("/recipes/{recipeId}/comments", status_code=201)
def add_comment(recipeId: int, comment: Comment):
    c.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = c.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    c.execute("INSERT INTO comments (recipe_id, comment) VALUES (?, ?)", (recipeId, comment.comment))
    conn.commit()
    return {"message": "Comment added successfully"}

# Rate a recipe
@app.post("/recipes/{recipeId}/ratings", status_code=201)
def rate_recipe(recipeId: int, rating: Rating):
    c.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = c.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Invalid rating")
    c.execute("INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)", (recipeId, rating.rating))
    conn.commit()
    return {"message": "Rating added successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)