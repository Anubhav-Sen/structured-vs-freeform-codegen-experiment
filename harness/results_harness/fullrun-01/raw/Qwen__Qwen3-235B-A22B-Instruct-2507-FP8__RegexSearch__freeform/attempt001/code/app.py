from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import List, Optional
import os
import re

app = FastAPI()

# Define the root directory for files
FILES_ROOT = "./files"

@app.get("/search")
def search_files(
    regex: str = Query(..., description="Regular expression pattern to search for in file contents"),
    directory: Optional[str] = Query(None, description="Directory to search in, relative to files root"),
    recursive: bool = Query(False, description="Whether to search recursively in subdirectories")
):
    # Construct the full path to search in
    if directory:
        search_path = os.path.join(FILES_ROOT, directory)
    else:
        search_path = FILES_ROOT

    # Validate the regex pattern
    try:
        pattern = re.compile(regex)
    except re.error as e:
        raise HTTPException(status_code=400, detail=f"Invalid regex pattern: {str(e)}")

    # Check if the search directory exists and is accessible
    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail=f"Directory not found: {search_path}")
    if not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {search_path}")

    matching_files = []

    try:
        # Walk through the directory based on recursive flag
        if recursive:
            for root, dirs, files in os.walk(search_path):
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    relative_path = os.path.relpath(file_path, search_path)
                    if _search_in_file(file_path, pattern):
                        matching_files.append(relative_path.replace("\\", "/"))  # Normalize path separators
        else:
            for item in os.listdir(search_path):
                item_path = os.path.join(search_path, item)
                if os.path.isfile(item_path):
                    relative_path = os.path.relpath(item_path, search_path)
                    if _search_in_file(item_path, pattern):
                        matching_files.append(relative_path.replace("\\", "/"))  # Normalize path separators
    except PermissionError as e:
        raise HTTPException(status_code=400, detail=f"Permission denied: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

    return {"files": matching_files}

def _search_in_file(file_path: str, pattern: re.Pattern) -> bool:
    """Search for the regex pattern in the given file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if pattern.search(line):
                    return True
    except (IOError, UnicodeDecodeError):
        # If the file can't be read or isn't text, skip it
        pass
    return False

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)