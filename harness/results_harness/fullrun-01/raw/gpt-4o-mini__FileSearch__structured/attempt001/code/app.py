from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

DATA_DIRECTORY = "/data"

class SearchRequest(BaseModel):
    search_content: str | None = None
    search_filename: str | None = None
    search_dir: str | None = None

@app.post("/search")
async def search_files(request: SearchRequest):
    search_dir = request.search_dir if request.search_dir else ""
    search_content = request.search_content
    search_filename = request.search_filename

    search_path = os.path.join(DATA_DIRECTORY, search_dir)
    
    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail="Invalid directory path")

    matched_files = []

    for root, _, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)

            if search_filename and search_filename in file:
                matched_files.append(file_path)
                continue

            if search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if search_content in content:
                            matched_files.append(file_path)
                except Exception as e:
                    # Handle exceptions for files that cannot be read
                    continue

    return {"files": matched_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)