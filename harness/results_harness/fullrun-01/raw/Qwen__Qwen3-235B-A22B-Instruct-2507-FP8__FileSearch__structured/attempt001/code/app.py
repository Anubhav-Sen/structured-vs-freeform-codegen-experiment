from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI(title="FileSearch", description="An API for checking if a file with given content or name exists on the server", version="1.0.11")

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

@app.post("/search", response_model=dict)
async def search_files(request: SearchRequest):
    # Validate that at least one search parameter is provided
    if request.search_content is None and request.search_filename is None:
        raise HTTPException(status_code=400, detail="Either search_content or search_filename must be provided")
    
    # Base directory
    base_dir = "/data"
    
    # Determine the directory to search in
    if request.search_dir:
        # Prevent directory traversal attacks
        if ".." in request.search_dir:
            raise HTTPException(status_code=400, detail="Invalid search directory")
        search_path = os.path.join(base_dir, request.search_dir.lstrip("/"))
    else:
        search_path = base_dir
    
    # Check if search directory exists
    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail=f"Search directory {search_path} does not exist")
    
    if not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail=f"Search directory {search_path} is not a directory")
    
    matching_files = []
    
    # Walk through the directory to find matching files
    for root, dirs, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            
            # Check if filename matches
            if request.search_filename and file == request.search_filename:
                matching_files.append(os.path.abspath(file_path))
                continue  # No need to check content if filename already matches
            
            # Check if content matches (only for text files, with error handling)
            if request.search_content is not None:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        if request.search_content in f.read():
                            matching_files.append(os.path.abspath(file_path))
                except (UnicodeDecodeError, PermissionError, IsADirectoryError, OSError):
                    # Skip binary files or files that can't be read
                    continue
    
    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)