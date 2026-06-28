import os
import json
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from starlette.requests import Request

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

def file_contains_content(file_path: str, content: str) -> bool:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return content in f.read()
    except (UnicodeDecodeError, PermissionError, IsADirectoryError, FileNotFoundError):
        return False

@app.post("/search")
async def search_files(request: SearchRequest) -> dict:
    # Validate that at least one search parameter is provided
    if not request.search_content and not request.search_filename:
        raise HTTPException(status_code=400, detail="At least one of 'search_content' or 'search_filename' must be provided")
    
    # Determine the base directory to search in
    base_dir = "/data"
    if request.search_dir:
        # Resolve relative path against /data
        search_dir = request.search_dir.strip()
        if search_dir.startswith('/'):
            search_dir = search_dir[1:]
        base_dir = os.path.join(base_dir, search_dir)
    else:
        base_dir = "/data"
    
    # If the base directory doesn't exist, return empty result
    if not os.path.exists(base_dir) or not os.path.isdir(base_dir):
        return {"files": []}
    
    matching_files = []
    
    # Walk through all files in the directory tree
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            file_path = os.path.join(root, file)
            relative_path = os.path.relpath(file_path, "/")
            # Ensure path starts with /data
            if not relative_path.startswith("data"):
                continue
            full_path = "/" + relative_path
            
            # Check if filename matches (if specified)
            filename_match = False
            if request.search_filename:
                if request.search_filename in file:
                    filename_match = True
            else:
                filename_match = True  # No filename filter means this condition is satisfied
            
            # Check if content matches (if specified)
            content_match = False
            if request.search_content:
                if file_contains_content(file_path, request.search_content):
                    content_match = True
            else:
                content_match = True  # No content filter means this condition is satisfied
            
            # File matches if both conditions (that are active) are satisfied
            if filename_match and content_match:
                matching_files.append(full_path)
    
    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)