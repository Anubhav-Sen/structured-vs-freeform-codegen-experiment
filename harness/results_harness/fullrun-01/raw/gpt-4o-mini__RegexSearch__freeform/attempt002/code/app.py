from fastapi import FastAPI, Query, HTTPException
import os
import re
from typing import List, Optional

app = FastAPI()

FILES_ROOT = './files'

def search_files(directory: str, regex_pattern: str, recursive: bool) -> List[str]:
    matched_files = []
    full_directory = os.path.join(FILES_ROOT, directory)

    if not os.path.exists(full_directory) or not os.path.isdir(full_directory):
        raise HTTPException(status_code=400, detail="Invalid directory path.")

    pattern = re.compile(regex_pattern)

    for root, dirs, files in os.walk(full_directory):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if pattern.search(content):
                        matched_files.append(os.path.relpath(file_path, full_directory))
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Error reading file {file_path}: {str(e)}")
        
        if not recursive:
            break

    return matched_files

@app.get("/search")
async def search(regex: str, directory: Optional[str] = Query("", regex=r"^.*$"), recursive: Optional[bool] = Query(False)):
    try:
        return {"files": search_files(directory, regex, recursive)}
    except re.error:
        raise HTTPException(status_code=400, detail="Malformed regex pattern.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)