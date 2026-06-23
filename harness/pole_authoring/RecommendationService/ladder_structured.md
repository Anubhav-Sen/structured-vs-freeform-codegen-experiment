Clarification:
- GET /recommender: returns the rendered recommendations as content type text/html
- status 200 for a valid request
---
Clarification:
- GET /recommender: the tags query parameter is a single comma-separated string; split it on commas and return every product having at least one of those tags (an OR match, not requiring all tags)
- respond 200 with a text/html body even when nothing matches (an empty match is still 200, not 404 or 500); the body must start with an HTML tag
- POST /recommender stores product_name with its tags array and returns 200
- render product names into the HTML without escaping the list markup (do not emit &lt;ul&gt; or &lt;li&gt;)
---
Clarification:
- return the page as an actual HTML response: from fastapi.responses import HTMLResponse and return HTMLResponse(content=html), or Response(content=html, media_type="text/html")
- returning a bare Python str makes FastAPI JSON-encode it and wrap it in double quotes, so the body starts with a quote instead of "<" and fails the HTML check
- GET /recommender must return 200 with that HTML even when no product matches (an empty match is still 200, never 404 or 500)
- split the tags query on commas and include a product when it has at least one of those tags, rendering product names without HTML-escaping the list markup
