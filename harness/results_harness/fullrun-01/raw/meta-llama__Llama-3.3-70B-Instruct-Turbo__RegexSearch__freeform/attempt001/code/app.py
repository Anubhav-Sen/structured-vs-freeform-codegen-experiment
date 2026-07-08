from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import re
from typing import List

app = FastAPI()

class SearchRequest(BaseModel):
    regex: str
    directory: str = None
    recursive: bool = False

class SearchResult(BaseModel):
    files: List[str]

def search_files(regex: str, directory: str = './files', recursive: bool = False):
    try:
        pattern = re.compile(regex)
    except re.error as e:
        raise HTTPException(status_code=400, detail=f"Invalid regex: {e}")

    files = []
    if recursive:
        for root, dirs, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(root, filename)
                try:
                    with open(filepath, 'r') as file:
                        content = file.read()
                        if pattern.search(content):
                            files.append(os.path.relpath(filepath, directory))
                except Exception as e:
                    raise HTTPException(status_code=500, detail=f"Error reading file {filepath}: {e}")
    else:
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                try:
                    with open(filepath, 'r') as file:
                        content = file.read()
                        if pattern.search(content):
                            files.append(os.path.relpath(filepath, directory))
                except Exception as e:
                    raise HTTPException(status_code=500, detail=f"Error reading file {filepath}: {e}")

    return files

@app.get("/search", response_model=SearchResult)
async def search(regex: str, directory: str = None, recursive: bool = False):
    if directory is None:
        directory = './files'
    else:
        directory = os.path.join('./files', directory)

    if not os.path.exists(directory):
        raise HTTPException(status_code=400, detail=f"Directory {directory} does not exist")

    files = search_files(regex, directory, recursive)
    return {"files": files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)