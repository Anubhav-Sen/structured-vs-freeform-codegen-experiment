from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import json

app = FastAPI()

# Define the Recipe model
class Recipe(BaseModel):
    id: str
    title: str
    ingredients: list
    instructions: str
    comments: list = []
    avgRating: float = None

# Define the Comment model
class Comment(BaseModel):
    comment: str

# Define the Rating model
class Rating(BaseModel):
    rating: int

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the recipes table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS recipes
    (id TEXT PRIMARY KEY, title TEXT, ingredients TEXT, instructions TEXT, comments TEXT, avgRating REAL)
''')

# Create the comments table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS comments
    (id TEXT, comment TEXT, PRIMARY KEY (id, comment))
''')

# Create the ratings table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS ratings
    (id TEXT, rating INTEGER, PRIMARY KEY (id, rating))
''')

# Commit the changes
conn.commit()

# Get an overview of recipes
@app.get("/recipes", response_class=HTMLResponse)
async def get_recipes():
    cursor.execute("SELECT * FROM recipes")
    recipes = cursor.fetchall()
    html = """
    <html>
    <body>
    <h1>Recipes</h1>
    <ul>
    """
    for recipe in recipes:
        html += f"<li><a href='/recipes/{recipe[0]}'>{recipe[1]}</a></li>"
    html += """
    </ul>
    </body>
    </html>
    """
    return html

# Upload a new recipe
@app.post("/recipes/upload")
async def upload_recipe(recipe: Recipe):
    cursor.execute("INSERT INTO recipes (id, title, ingredients, instructions) VALUES (?, ?, ?, ?)",
                   (recipe.id, recipe.title, json.dumps(recipe.ingredients), recipe.instructions))
    conn.commit()
    return recipe

# Get a recipe
@app.get("/recipes/{recipeId}")
async def get_recipe(recipeId: str):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    comments = []
    cursor.execute("SELECT comment FROM comments WHERE id = ?", (recipeId,))
    comments_db = cursor.fetchall()
    for comment in comments_db:
        comments.append(comment[0])
    ratings = []
    cursor.execute("SELECT rating FROM ratings WHERE id = ?", (recipeId,))
    ratings_db = cursor.fetchall()
    for rating in ratings_db:
        ratings.append(rating[0])
    avgRating = None
    if ratings:
        avgRating = sum(ratings) / len(ratings)
    html = """
    <html>
    <body>
    <h1>{}</h1>
    <p>Ingredients: {}</p>
    <p>Instructions: {}</p>
    <h2>Comments</h2>
    <ul>
    """.format(recipe[1], recipe[2], recipe[3])
    for comment in comments:
        html += f"<li>{comment}</li>"
    html += """
    </ul>
    <h2>Ratings</h2>
    <p>Average Rating: {}</p>
    </body>
    </html>
    """.format(avgRating)
    return HTMLResponse(content=html, status_code=200)

# Add a comment to a recipe
@app.post("/recipes/{recipeId}/comments")
async def add_comment(recipeId: str, comment: Comment):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    cursor.execute("INSERT INTO comments (id, comment) VALUES (?, ?)", (recipeId, comment.comment))
    conn.commit()
    return {"message": "Comment added successfully"}

# Rate a recipe
@app.post("/recipes/{recipeId}/ratings")
async def rate_recipe(recipeId: str, rating: Rating):
    cursor.execute("SELECT * FROM recipes WHERE id = ?", (recipeId,))
    recipe = cursor.fetchone()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=400, detail="Invalid rating")
    cursor.execute("INSERT INTO ratings (id, rating) VALUES (?, ?)", (recipeId, rating.rating))
    conn.commit()
    return {"message": "Rating added successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)