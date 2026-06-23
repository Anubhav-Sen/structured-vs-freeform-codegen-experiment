Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- order every function's parameters so that parameters without a default come before any parameter that has a default, or Python raises SyntaxError: parameter without a default follows parameter with a default
- if a required value must come after one with a default, give it an explicit FastAPI default such as Body(...) or Query(...)
---
Boot fix:
- import response classes from fastapi.responses, for example "from fastapi.responses import PlainTextResponse, HTMLResponse, Response"; do not access them through the FastAPI class
- writing FastAPI.responses.PlainTextResponse (or reaching them via the app object) raises "AttributeError: type object 'FastAPI' has no attribute 'responses'" at import
