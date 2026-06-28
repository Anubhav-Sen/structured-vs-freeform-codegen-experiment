from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional
import os
import json

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

def search_files(search_content: Optional[str], search_filename: Optional[str], search_dir: Optional[str]):
    files = []
    data_dir = '/data'
    if search_dir:
        search_dir = os.path.join(data_dir, search_dir)
    else:
        search_dir = data_dir

    for root, dirs, filenames in os.walk(search_dir):
        for filename in filenames:
            filepath = os.path.join(root, filename)
            if search_filename and search_filename not in filename:
                continue
            if search_content:
                try:
                    with open(filepath, 'r') as file:
                        content = file.read()
                        if search_content not in content:
                            continue
                except Exception as e:
                    print(f"Error reading file {filepath}: {e}")
                    continue
            files.append(filepath)
    return files

@app.post("/search")
async def search(request: SearchRequest):
    files = search_files(request.search_content, request.search_filename, request.search_dir)
    return {"files": files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)