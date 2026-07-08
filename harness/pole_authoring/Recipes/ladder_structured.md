Clarification:
- recipe upload fields: title, ingredients (array), instructions
- success: response 201
---
Clarification:
- POST /recipes/upload accepts JSON {title (string), ingredients (array of strings), instructions (string)} and requires no other field; return 201 with a JSON object that includes an "id" string
- GET /recipes returns a 200 text/html overview page listing recipe titles; it must not raise a 500 whether or not any recipes exist yet
---
Clarification:
- POST /recipes/{recipeId}/comments accepts {comment} and returns 201, and POST /recipes/{recipeId}/ratings accepts {rating} (1 to 5) and returns 201; register these exact paths so they do not 404
- GET /recipes/{recipeId} returns a text/html page containing the recipe title, every ingredient, the instructions, all its comments, and the average rating rounded to one decimal (for example 4.5)
- GET /recipes returns a text/html overview listing recipe titles including the highest rated and the most recently added, and must not raise a 500 whether or not recipes exist
- POST /recipes/upload returns 201 with a JSON object containing an "id" string and must not raise a 500
---
Clarification:
- on GET /recipes/{recipeId} render each ingredient as its own list item containing the exact ingredient string, so an ingredient like "Spices, as desired" appears verbatim with single spaces and is found as a substring
- do not join the ingredients into one comma-separated sentence and do not collapse or add spaces; the page must contain each ingredient string exactly as it was uploaded
---
Clarification:
- interpolate the actual instructions text into the HTML: the page must contain the real instructions string (for example "Boil pasta. Cook pancetta. Mix eggs and cheese. Combine all.") and must never contain the literal placeholder {recipe['instructions']}, which appears when an f-string prefix or format call is missing
- GET /recipes/{recipeId} and POST /recipes/upload must not raise a 500; render every stored field (title, ingredients, instructions, comments, average rating) from its actual value
