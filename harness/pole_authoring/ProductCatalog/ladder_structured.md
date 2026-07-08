Clarification:
- a product may carry arbitrary extra attributes beyond the required fields
- accept and store those extra attributes
- search matches a value in any attribute, not only the fixed ones
---
Clarification:
- POST /add accepts a JSON object with a required "name" plus any number of additional string properties under arbitrary keys; do not reject unknown fields with 422
- accept the body as a free-form mapping (for example dict[str, str], or a model that allows extra fields) rather than a fixed set of fields, and store every extra property
- GET /search returns 200 with a JSON object whose key is exactly "results", an array of matching products
- a product matches when the query is a substring of its name or equals any of its property values; include each product's extra properties in its result object
---
Clarification:
- GET /search?query=... returns 200 with a JSON object {"results": [ ... ]}; the key is exactly "results" (plural), never "result", and results is an array of product objects
- each product object is a JSON object (a dict) carrying name plus all of that product's extra properties; do not return a bare array and do not index a list with a string key
- a product matches when the query is a substring of its name or equals any of its property values; return the matching product objects
- when adding, keep each product's arbitrary extra string properties so they can be searched and returned
