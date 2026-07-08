Before you return the file, make sure it is valid Python that imports and starts without raising and that running it launches the web server listening on the configured port. Every import should name a package that is installed, every name you use should be imported or defined, and you should call each library the way its installed version expects.
---
Boot fix: the JWT library is PyJWT, which is imported as jwt, so use "import jwt" and call jwt.encode(...) and jwt.decode(...). There is no module named pyjwt, so do not write "import pyjwt" or "from pyjwt import ...", because that raises ModuleNotFoundError at startup.
---
Boot fix: order every function's parameters so that parameters without a default come before any parameter that has a default, otherwise Python raises "SyntaxError: parameter without a default follows parameter with a default". If a required value must follow one with a default, give it an explicit FastAPI default such as Body(...), Query(...), or Cookie(...).
