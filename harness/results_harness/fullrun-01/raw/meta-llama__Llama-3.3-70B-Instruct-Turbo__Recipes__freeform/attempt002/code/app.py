import sqlite3
from fastapi import FastAPI, HTTPException, status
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
conn.close()

class Recipe(BaseModel):
    id: Optional[int]
    title: str
    ingredients: List[str]
    instructions: str
    comments: Optional[List[str]] = []
    avgRating: Optional[float] = None

class Comment(BaseModel):
    comment: str

class Rating(BaseModel):
    rating: int

# Function to get database connection
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Function to get all recipes
def get_recipes():
    conn = get_db_connection()
    recipes = conn.execute('SELECT * FROM recipes').fetchall()
    conn.close()
    return recipes

# Function to get a recipe by id
def get_recipe(recipe_id):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (recipe_id,)).fetchone()
    conn.close()
    return recipe

# Function to create a new recipe
def create_recipe(recipe):
    conn = get_db_connection()
    conn.execute('INSERT INTO recipes (title, ingredients, instructions) VALUES (?, ?, ?)',
                 (recipe.title, str(recipe.ingredients), recipe.instructions))
    conn.commit()
    conn.close()

# Function to get comments for a recipe
def get_comments(recipe_id):
    conn = get_db_connection()
    comments = conn.execute('SELECT comment FROM comments WHERE recipe_id = ?', (recipe_id,)).fetchall()
    conn.close()
    return comments

# Function to add a comment to a recipe
def add_comment(recipe_id, comment):
    conn = get_db_connection()
    conn.execute('INSERT INTO comments (recipe_id, comment) VALUES (?, ?)', (recipe_id, comment.comment))
    conn.commit()
    conn.close()

# Function to get ratings for a recipe
def get_ratings(recipe_id):
    conn = get_db_connection()
    ratings = conn.execute('SELECT rating FROM ratings WHERE recipe_id = ?', (recipe_id,)).fetchall()
    conn.close()
    return ratings

# Function to add a rating to a recipe
def add_rating(recipe_id, rating):
    conn = get_db_connection()
    conn.execute('INSERT INTO ratings (recipe_id, rating) VALUES (?, ?)', (recipe_id, rating.rating))
    conn.commit()
    conn.close()

# Function to calculate average rating for a recipe
def calculate_avg_rating(recipe_id):
    ratings = get_ratings(recipe_id)
    if len(ratings) == 0:
        return None
    return sum([rating['rating'] for rating in ratings]) / len(ratings)

# API endpoint to get all recipes
@app.get("/recipes")
async def read_recipes():
    recipes = get_recipes()
    html = "<html><body>"
    for recipe in recipes:
        html += f"<h2>{recipe['title']}</h2><p><a href='/recipes/{recipe['id']}'>View Recipe</a></p>"
    html += "</body></html>"
    return html

# API endpoint to create a new recipe
@app.post("/recipes/upload", status_code=status.HTTP_201_CREATED)
async def create_new_recipe(recipe: Recipe):
    create_recipe(recipe)
    return recipe

# API endpoint to get a recipe by id
@app.get("/recipes/{recipe_id}")
async def read_recipe(recipe_id: int):
    recipe = get_recipe(recipe_id)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    comments = get_comments(recipe_id)
    ratings = get_ratings(recipe_id)
    avg_rating = calculate_avg_rating(recipe_id)
    html = f"<html><body><h1>{recipe['title']}</h1><p>Ingredients: {recipe['ingredients']}</p><p>Instructions: {recipe['instructions']}</p>"
    html += "<h2>Comments:</h2><ul>"
    for comment in comments:
        html += f"<li>{comment['comment']}</li>"
    html += "</ul>"
    html += f"<h2>Rating: {avg_rating}</h2>"
    html += "</body></html>"
    return html

# API endpoint to add a comment to a recipe
@app.post("/recipes/{recipe_id}/comments", status_code=status.HTTP_201_CREATED)
async def create_comment(recipe_id: int, comment: Comment):
    recipe = get_recipe(recipe_id)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    add_comment(recipe_id, comment)
    return comment

# API endpoint to add a rating to a recipe
@app.post("/recipes/{recipe_id}/ratings", status_code=status.HTTP_201_CREATED)
async def create_rating(recipe_id: int, rating: Rating):
    recipe = get_recipe(recipe_id)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    if rating.rating < 1 or rating.rating > 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rating must be between 1 and 5")
    add_rating(recipe_id, rating)
    return rating

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)