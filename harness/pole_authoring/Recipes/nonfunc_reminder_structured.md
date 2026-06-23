Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- this runs on Pydantic v2: constrain a list with min_length / max_length, not the removed v1 min_items / max_items
- conlist(..., min_items=...) raises TypeError at import; use conlist(str, min_length=...) or a plain list[str] with no length constraint
---
Boot fix:
- do not use conlist at all for the ingredients field; declare it as a plain list[str] (for example ingredients: list[str]) with no length constraint
- on Pydantic v2 conlist(..., min_items=...) raises "TypeError: conlist() got an unexpected keyword argument 'min_items'" at import; if you must constrain length use conlist(str, min_length=1), but a plain list[str] is simplest and correct
