from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from typing import List, Optional

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

DATA_DIR = "/data"

def search_files(search_content: Optional[str], search_filename: Optional[str], search_dir: Optional[str]) -> List[str]:
    results = []
    search_path = os.path.join(DATA_DIR, search_dir) if search_dir else DATA_DIR

    for root, dirs, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and search_filename not in file:
                continue
            
            if search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if search_content in content:
                            results.append(file_path)
                except (IOError, UnicodeDecodeError):
                    continue
            else:
                results.append(file_path)

    return [os.path.abspath(file) for file in results]

@app.post("/search")
async def search(request: SearchRequest):
    try:
        files = search_files(request.search_content, request.search_filename, request.search_dir)
        return {"files": files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)