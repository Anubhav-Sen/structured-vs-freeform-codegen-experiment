Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- the JWT library is PyJWT and it is imported as jwt: use "import jwt" and call jwt.encode(...) / jwt.decode(...)
- there is no module named pyjwt, so do not write "import pyjwt" or "from pyjwt import ...", which raises ModuleNotFoundError at startup
---
Boot fix:
- order every function's parameters so that parameters without a default come before any parameter that has a default, or Python raises "SyntaxError: parameter without a default follows parameter with a default"
- if a required value must follow one with a default, give it an explicit FastAPI default such as Body(...), Query(...), or Cookie(...)
