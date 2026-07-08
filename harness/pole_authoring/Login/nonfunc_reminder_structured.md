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
