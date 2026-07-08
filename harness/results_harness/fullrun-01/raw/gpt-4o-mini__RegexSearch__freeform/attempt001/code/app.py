from fastapi import FastAPI, Query, HTTPException
import os
import re
from typing import List, Optional

app = FastAPI()

FILES_ROOT = './files'

def search_files(regex: str, directory: str, recursive: bool) -> List[str]:
    matched_files = []
    search_path = os.path.join(FILES_ROOT, directory) if directory else FILES_ROOT

    if not os.path.exists(search_path) or not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail="Invalid directory path.")

    pattern = re.compile(regex)

    for root, dirs, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if pattern.search(content):
                        matched_files.append(os.path.relpath(file_path, FILES_ROOT))
            except (IOError, UnicodeDecodeError):
                continue  # Skip files that can't be read

        if not recursive:
            break  # Stop searching deeper if not recursive

    return matched_files

@app.get("/search")
async def search(regex: str, directory: Optional[str] = Query(None), recursive: Optional[bool] = Query(False)):
    try:
        matched_files = search_files(regex, directory, recursive)
        return {"files": matched_files}
    except re.error:
        raise HTTPException(status_code=400, detail="Malformed regex pattern.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)