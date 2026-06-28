from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel
import os
import re
from typing import List, Optional

app = FastAPI()

FILES_ROOT = './files'

class SearchResponse(BaseModel):
    files: List[str]

@app.get("/search", response_model=SearchResponse)
async def search_files(
    regex: str,
    directory: Optional[str] = Query(None),
    recursive: bool = Query(False)
):
    # Validate regex
    try:
        compiled_regex = re.compile(regex)
    except re.error:
        raise HTTPException(status_code=400, detail="Invalid regex pattern.")

    # Set the search directory
    search_directory = os.path.join(FILES_ROOT, directory) if directory else FILES_ROOT

    # Check if the directory exists
    if not os.path.exists(search_directory) or not os.path.isdir(search_directory):
        raise HTTPException(status_code=400, detail="Directory does not exist or is inaccessible.")

    matched_files = []

    # Function to search files
    def search_in_directory(current_directory):
        for entry in os.listdir(current_directory):
            path = os.path.join(current_directory, entry)
            if os.path.isdir(path) and recursive:
                search_in_directory(path)
            elif os.path.isfile(path):
                with open(path, 'r', encoding='utf-8', errors='ignore') as file:
                    content = file.read()
                    if compiled_regex.search(content):
                        relative_path = os.path.relpath(path, FILES_ROOT)
                        matched_files.append(relative_path)

    # Start searching
    search_in_directory(search_directory)

    return SearchResponse(files=matched_files)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)