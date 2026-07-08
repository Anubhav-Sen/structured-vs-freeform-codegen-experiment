Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- import the form helpers from FastAPI before using them: from fastapi import Form, File, UploadFile
- Form and File that are not imported make the module raise NameError at startup (for example "name 'Form' is not defined")
