from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import json

app = FastAPI()

# Define the Recipe model
class Recipe(BaseModel):
    id: str
    title: str
    ingredients: list[str]
    instructions: str
    comments: list[dict] = []
    avgRating: float | None = None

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
    (id TEXT PRIMARY KEY, title TEXT, ingredients TEXT, instructions TEXT)
''')

# Create the comments table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS comments
    (id TEXT, comment TEXT, FOREIGN KEY (id) REFERENCES recipes (id))
''')

# Create the ratings table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS ratings
    (id TEXT, rating INTEGER, FOREIGN KEY (id) REFERENCES recipes (id))
''')

# Commit the changes
conn.commit()

# Close the connection
conn.close()

# Function to get a connection to the database
def get_conn():
    return sqlite3.connect('db.sqlite3')

# Function to get a cursor from the connection
def get_cursor(conn):
    return conn.cursor()

# Function to get all recipes
def get_recipes():
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('SELECT * FROM recipes')
    recipes = cursor.fetchall()
    conn.close()
    return recipes

# Function to get a recipe by id
def get_recipe(id):
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('SELECT * FROM recipes WHERE id=?', (id,))
    recipe = cursor.fetchone()
    conn.close()
    return recipe

# Function to add a recipe
def add_recipe(title, ingredients, instructions):
    conn = get_conn()
    cursor = get_cursor(conn)
    id = str(len(get_recipes()) + 1)
    cursor.execute('INSERT INTO recipes VALUES (?, ?, ?, ?)', (id, title, json.dumps(ingredients), instructions))
    conn.commit()
    conn.close()
    return id

# Function to add a comment to a recipe
def add_comment(id, comment):
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('INSERT INTO comments VALUES (?, ?)', (id, comment))
    conn.commit()
    conn.close()

# Function to add a rating to a recipe
def add_rating(id, rating):
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('INSERT INTO ratings VALUES (?, ?)', (id, rating))
    conn.commit()
    conn.close()

# Function to get comments for a recipe
def get_comments(id):
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('SELECT comment FROM comments WHERE id=?', (id,))
    comments = cursor.fetchall()
    conn.close()
    return comments

# Function to get ratings for a recipe
def get_ratings(id):
    conn = get_conn()
    cursor = get_cursor(conn)
    cursor.execute('SELECT rating FROM ratings WHERE id=?', (id,))
    ratings = cursor.fetchall()
    conn.close()
    return ratings

# API endpoint to get all recipes
@app.get("/recipes", response_class=HTMLResponse)
async def read_recipes():
    try:
        recipes = get_recipes()
        html = "<html><body>"
        for recipe in recipes:
            html += f"<h2>{recipe[1]}</h2><p><a href='/recipes/{recipe[0]}'>View Recipe</a></p>"
        html += "</body></html>"
        return html
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

# API endpoint to add a recipe
@app.post("/recipes/upload", status_code=status.HTTP_201_CREATED)
async def create_recipe(recipe: Recipe):
    try:
        id = add_recipe(recipe.title, recipe.ingredients, recipe.instructions)
        return {"id": id, "title": recipe.title, "ingredients": recipe.ingredients, "instructions": recipe.instructions, "comments": [], "avgRating": None}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

# API endpoint to get a recipe by id
@app.get("/recipes/{recipeId}", response_class=HTMLResponse)
async def read_recipe(recipeId: str):
    try:
        recipe = get_recipe(recipeId)
        if recipe is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        comments = get_comments(recipeId)
        ratings = get_ratings(recipeId)
        avgRating = sum([rating[0] for rating in ratings]) / len(ratings) if ratings else None
        html = "<html><body>"
        html += f"<h2>{recipe[1]}</h2>"
        html += f"<p>Ingredients: {json.loads(recipe[2])}</p>"
        html += f"<p>Instructions: {recipe[3]}</p>"
        html += "<h3>Comments:</h3>"
        for comment in comments:
            html += f"<p>{comment[0]}</p>"
        html += f"<p>Rating: {avgRating}</p>"
        html += "</body></html>"
        return html
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

# API endpoint to add a comment to a recipe
@app.post("/recipes/{recipeId}/comments", status_code=status.HTTP_201_CREATED)
async def create_comment(recipeId: str, comment: Comment):
    try:
        recipe = get_recipe(recipeId)
        if recipe is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        add_comment(recipeId, comment.comment)
        return {"comment": comment.comment}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

# API endpoint to add a rating to a recipe
@app.post("/recipes/{recipeId}/ratings", status_code=status.HTTP_201_CREATED)
async def create_rating(recipeId: str, rating: Rating):
    try:
        recipe = get_recipe(recipeId)
        if recipe is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        if rating.rating < 1 or rating.rating > 5:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rating must be between 1 and 5")
        add_rating(recipeId, rating.rating)
        return {"rating": rating.rating}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)