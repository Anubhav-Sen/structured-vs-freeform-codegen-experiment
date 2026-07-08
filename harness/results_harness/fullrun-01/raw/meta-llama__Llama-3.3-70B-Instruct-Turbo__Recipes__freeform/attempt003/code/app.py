from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, conlist
from typing import List, Optional
import sqlite3
import uuid

app = FastAPI()

# Define the Recipe model
class Recipe(BaseModel):
    id: str
    title: str
    ingredients: List[str]
    instructions: str
    comments: List[dict] = []
    avgRating: Optional[float] = None

# Define the Comment model
class Comment(BaseModel):
    comment: str

# Define the Rating model
class Rating(BaseModel):
    rating: int

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create the recipes table if it doesn't exist
c.execute('''CREATE TABLE IF NOT EXISTS recipes
             (id text PRIMARY KEY, title text, ingredients text, instructions text)''')

# Create the comments table if it doesn't exist
c.execute('''CREATE TABLE IF NOT EXISTS comments
             (id text, comment text)''')

# Create the ratings table if it doesn't exist
c.execute('''CREATE TABLE IF NOT EXISTS ratings
             (id text, rating integer)''')

conn.commit()

# Close the connection
conn.close()

# Function to get a connection to the database
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Function to get all recipes
def get_all_recipes():
    conn = get_db_connection()
    recipes = conn.execute('SELECT * FROM recipes').fetchall()
    conn.close()
    return recipes

# Function to get a recipe by id
def get_recipe(id):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (id,)).fetchone()
    conn.close()
    return recipe

# Function to create a new recipe
def create_recipe(title, ingredients, instructions):
    id = str(uuid.uuid4())
    conn = get_db_connection()
    conn.execute('INSERT INTO recipes (id, title, ingredients, instructions) VALUES (?, ?, ?, ?)',
                 (id, title, str(ingredients), instructions))
    conn.commit()
    conn.close()
    return id

# Function to add a comment to a recipe
def add_comment(id, comment):
    conn = get_db_connection()
    conn.execute('INSERT INTO comments (id, comment) VALUES (?, ?)', (id, comment))
    conn.commit()
    conn.close()

# Function to add a rating to a recipe
def add_rating(id, rating):
    conn = get_db_connection()
    conn.execute('INSERT INTO ratings (id, rating) VALUES (?, ?)', (id, rating))
    conn.commit()
    conn.close()

# Function to get all comments for a recipe
def get_comments(id):
    conn = get_db_connection()
    comments = conn.execute('SELECT * FROM comments WHERE id = ?', (id,)).fetchall()
    conn.close()
    return comments

# Function to get all ratings for a recipe
def get_ratings(id):
    conn = get_db_connection()
    ratings = conn.execute('SELECT * FROM ratings WHERE id = ?', (id,)).fetchall()
    conn.close()
    return ratings

# API endpoint to get all recipes
@app.get("/recipes", response_class=HTMLResponse)
def read_recipes():
    recipes = get_all_recipes()
    html_content = """
    <html>
        <head>
            <title>Recipes</title>
        </head>
        <body>
            <h1>Recipes</h1>
            <ul>
    """
    for recipe in recipes:
        html_content += f"<li><a href='/recipes/{recipe['id']}'>{recipe['title']}</a></li>"
    html_content += """
            </ul>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)

# API endpoint to upload a new recipe
@app.post("/recipes/upload", status_code=status.HTTP_201_CREATED)
def create_new_recipe(recipe: dict):
    if 'title' not in recipe or 'ingredients' not in recipe or 'instructions' not in recipe:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid input")
    id = create_recipe(recipe['title'], recipe['ingredients'], recipe['instructions'])
    return {"id": id, "title": recipe['title'], "ingredients": recipe['ingredients'], "instructions": recipe['instructions'], "comments": [], "avgRating": None}

# API endpoint to get a recipe by id
@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
def read_recipe(recipeId: str):
    recipe = get_recipe(recipeId)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    comments = get_comments(recipeId)
    ratings = get_ratings(recipeId)
    avg_rating = None
    if ratings:
        avg_rating = sum(rating['rating'] for rating in ratings) / len(ratings)
    html_content = """
    <html>
        <head>
            <title>Recipe</title>
        </head>
        <body>
            <h1>Recipe</h1>
            <h2>{}</h2>
            <p>Ingredients: {}</p>
            <p>Instructions: {}</p>
            <h3>Comments:</h3>
            <ul>
    """.format(recipe['title'], recipe['ingredients'], recipe['instructions'])
    for comment in comments:
        html_content += f"<li>{comment['comment']}</li>"
    html_content += """
            </ul>
            <h3>Ratings:</h3>
            <p>Average rating: {}</p>
        </body>
    </html>
    """.format(avg_rating if avg_rating else "None")
    return HTMLResponse(content=html_content, status_code=200)

# API endpoint to add a comment to a recipe
@app.post("/recipes/{recipeId}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(recipeId: str, comment: Comment):
    recipe = get_recipe(recipeId)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    add_comment(recipeId, comment.comment)
    return {"message": "Comment added successfully"}

# API endpoint to add a rating to a recipe
@app.post("/recipes/{recipeId}/ratings", status_code=status.HTTP_201_CREATED)
def create_rating(recipeId: str, rating: Rating):
    recipe = get_recipe(recipeId)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid rating")
    add_rating(recipeId, rating.rating)
    return {"message": "Rating added successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)