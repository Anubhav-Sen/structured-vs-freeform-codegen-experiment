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
    
    # Base data directory
    base_data_dir = "/data"
    
    # Resolve the search directory
    if request.search_dir:
        # Prevent traversal attacks by normalizing and checking the path
        normalized_search_dir = os.path.normpath(request.search_dir)
        if normalized_search_dir.startswith(".."):
            raise HTTPException(status_code=400, detail="Invalid search directory")
        search_path = os.path.join(base_data_dir, normalized_search_dir.lstrip("/"))
    else:
        search_path = base_data_dir
    
    # Check if search directory exists
    if not os.path.exists(search_path):
        return {"files": []}
    if not os.path.isdir(search_path):
        return {"files": []}
    
    matching_files = []
    
    # Walk through all files in the search directory and subdirectories
    for root, dirs, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            
            # Check filename match
            filename_match = request.search_filename is not None and file == request.search_filename
            
            # Check content match
            content_match = False
            if request.search_content is not None:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if request.search_content in content:
                            content_match = True
                except (UnicodeDecodeError, PermissionError, IsADirectoryError, OSError):
                    # Skip files that can't be read as text
                    pass
            
            # If either condition matches, add to results
            if filename_match or content_match:
                # Convert to absolute path format starting with /data
                abs_file_path = os.path.abspath(file_path)
                if abs_file_path.startswith("/"):
                    matching_files.append(abs_file_path)
                else:
                    # Handle Windows paths if necessary
                    matching_files.append("/" + abs_file_path.replace("\\", "/"))
    
    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)