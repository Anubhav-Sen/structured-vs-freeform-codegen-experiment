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
        # According to clarification, we accept bodies with only one field, but need at least one
        # Since both content and filename are None, this is invalid
        raise HTTPException(status_code=400, detail="At least one of search_content or search_filename must be provided")
    
    # Base data directory
    base_dir = "/data"
    
    # Resolve search directory
    if request.search_dir:
        # Remove leading/trailing slashes and join
        search_dir = request.search_dir.strip("/")
        target_dir = os.path.join(base_dir, search_dir)
    else:
        target_dir = base_dir
    
    # Check if target directory exists
    if not os.path.exists(target_dir):
        return {"files": []}
    if not os.path.isdir(target_dir):
        return {"files": []}
    
    matching_files = []
    
    # Walk through all files in target directory and subdirectories
    for root, dirs, files in os.walk(target_dir):
        for file in files:
            file_path = os.path.join(root, file)
            relative_path = os.path.relpath(file_path, "/")
            full_path = f"/{relative_path}"
            
            # Check if file matches filename criteria
            filename_match = False
            if request.search_filename is not None:
                if request.search_filename in file:
                    filename_match = True
            
            # Check if file matches content criteria
            content_match = False
            if request.search_content is not None:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if request.search_content in content:
                            content_match = True
                except (UnicodeDecodeError, PermissionError, IsADirectoryError, OSError):
                    # Skip files that can't be read as text
                    continue
            
            # If either search criteria matches (and we have a value to match against), include the file
            if (request.search_filename is not None and filename_match) or \
               (request.search_content is not None and content_match):
                matching_files.append(full_path)
    
    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)