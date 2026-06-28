from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

@app.post("/search")
def search_files(request: SearchRequest):
    # Validate that at least one search parameter is provided
    if not request.search_content and not request.search_filename:
        raise HTTPException(status_code=400, detail="At least one of 'search_content' or 'search_filename' must be provided")
    
    # Base directory
    base_dir = "/data"
    
    # Determine the directory to search in
    if request.search_dir:
        # Normalize the path to prevent directory traversal
        search_dir = os.path.normpath(request.search_dir)
        # Prevent absolute paths or going up the directory tree
        if search_dir.startswith("..") or os.path.isabs(search_dir):
            raise HTTPException(status_code=400, detail="Invalid search directory")
        target_dir = os.path.join(base_dir, search_dir)
    else:
        target_dir = base_dir
    
    # Check if target directory exists
    if not os.path.exists(target_dir):
        raise HTTPException(status_code=400, detail="Search directory does not exist")
    
    if not os.path.isdir(target_dir):
        raise HTTPException(status_code=400, detail="Search directory is not a directory")
    
    matching_files = []
    
    # Walk through the directory to find matching files
    for root, dirs, files in os.walk(target_dir):
        for file in files:
            file_path = os.path.join(root, file)
            
            # Check if filename matches
            if request.search_filename and file == request.search_filename:
                matching_files.append(os.path.normpath(file_path))
                continue  # No need to check content if filename already matches
            
            # Check if content matches (only for text files, we'll try to read as text)
            if request.search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        if request.search_content in f.read():
                            matching_files.append(os.path.normpath(file_path))
                except (UnicodeDecodeError, PermissionError, IsADirectoryError, OSError):
                    # Skip files that can't be read as text or have permission issues
                    continue
    
    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)