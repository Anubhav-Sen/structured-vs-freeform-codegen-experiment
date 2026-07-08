Non-functional requirements:
- the file is valid Python that imports and starts without raising
- running the file launches the web server, listening on the configured port
- every import names a package that is installed
- every symbol used is imported or defined
- each library is called the way its installed version expects
---
Boot fix:
- the file must import without a SyntaxError; close every parenthesis, bracket, and quote, and keep each statement on valid lines
- inside an f-string do not reuse the same quote character that delimits it and do not place a backslash within the braces
---
Boot fix:
- to accept a product with a required name plus arbitrary extra string properties, use a plain dict[str, str] body, or a Pydantic model with model_config = ConfigDict(extra="allow"); do not define a field named __root__
- on Pydantic v2 a field called __root__ raises "TypeError: To define root models, use pydantic.RootModel rather than a field called '__root__'" at import; only use pydantic.RootModel if you genuinely need a root model
---
Boot fix:
- do not define any class with a field named __root__; on Pydantic v2 that raises "TypeError: To define root models, use pydantic.RootModel rather than a field called '__root__'" at import
- the simplest correct approach is to type the POST /add body as a plain dict, for example "async def add(payload: dict[str, str]):", and read name and the extra keys from that dict; avoid a Pydantic model for the free-form product entirely
