from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import re
import os

app = FastAPI(
    title="File Search API",
    description="API for searching files based on matching a given regex against their content.",
    version="1.0.0"
)

FILES_ROOT = "./files"

class SearchResponse(BaseModel):
    files: List[str]

@app.get("/search", response_model=SearchResponse)
async def search_files(
    regex: str = Query(..., description="The regex pattern to match partially against file contents, i.e. some part of the file content must match the regex."),
    directory: Optional[str] = Query(None, description="The directory path to search files in, relative to the files root directory."),
    recursive: bool = Query(False, description="Whether to search recursively in subdirectories.")
):
    try:
        compiled_regex = re.compile(regex)
    except re.error as e:
        raise HTTPException(status_code=400, detail=f"Invalid regex pattern: {str(e)}")

    # Construct the full path
    if directory:
        search_path = os.path.join(FILES_ROOT, directory)
    else:
        search_path = FILES_ROOT

    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail=f"Directory does not exist: {search_path}")

    if not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {search_path}")

    matching_files = []

    try:
        for root, dirs, files in os.walk(search_path):
            for file_name in files:
                file_path = os.path.join(root, file_name)
                # Compute the relative path from the search directory
                if directory:
                    relative_path = os.path.relpath(file_path, os.path.join(FILES_ROOT, directory))
                else:
                    relative_path = os.path.relpath(file_path, FILES_ROOT)

                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if compiled_regex.search(content):
                            matching_files.append(relative_path.replace("\\", "/"))  # Normalize path separators
                except (UnicodeDecodeError, PermissionError, IOError):
                    # Skip files that can't be read as text or due to permission issues
                    continue

            # If not recursive, don't traverse subdirectories
            if not recursive:
                break

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching files: {str(e)}")

    return SearchResponse(files=matching_files)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)