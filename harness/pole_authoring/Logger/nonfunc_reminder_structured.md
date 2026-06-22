Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- import response classes from fastapi.responses, for example "from fastapi.responses import PlainTextResponse, HTMLResponse, Response"; do not access them through the FastAPI class
- writing FastAPI.responses.PlainTextResponse (or reaching them via the app object) raises "AttributeError: type object 'FastAPI' has no attribute 'responses'" at import
