import os
import json
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from starlette.responses import JSONResponse

app = FastAPI()

# Define the request body model
class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

# Root directory where files are stored
DATA_DIR = "/data"

@app.post("/search")
def search_files(request: SearchRequest):
    # Validate that at least one search parameter is provided
    if not request.search_content and not request.search_filename:
        raise HTTPException(status_code=400, detail="At least one of 'search_content' or 'search_filename' must be provided")

    # Determine the directory to search in
    if request.search_dir:
        # Normalize and resolve the search directory relative to DATA_DIR
        search_path = os.path.normpath(os.path.join(DATA_DIR, request.search_dir.lstrip("/")))
    else:
        search_path = DATA_DIR

    # Check if the search path exists and is a directory
    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail="The specified search directory does not exist")
    if not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail="The specified search path is not a directory")

    matched_files = []

    # Walk through the directory recursively
    for root, dirs, files in os.walk(search_path):
        for file_name in files:
            file_path = os.path.join(root, file_name)

            # Check if filename matches (if specified)
            filename_match = request.search_filename is None or file_name == request.search_filename

            # Check if content matches (if specified)
            content_match = False
            if request.search_content is not None:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if request.search_content in content:
                            content_match = True
                except (UnicodeDecodeError, PermissionError, IsADirectoryError):
                    # Skip binary files or files we can't read
                    continue

            # If either condition matches, add the full path to results
            if filename_match or content_match:
                # Normalize the file path to use forward slashes
                normalized_path = os.path.normpath(file_path).replace(os.sep, '/')
                matched_files.append(normalized_path)

    # Return the list of matched file paths
    return JSONResponse(status_code=200, content={"files": matched_files})

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)