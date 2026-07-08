from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import json

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None
    search_filename: str | None
    search_dir: str | None

@app.post("/search")
async def search_files(request: SearchRequest):
    files = []
    search_dir = os.path.join("/data", request.search_dir or "")
    if not os.path.exists(search_dir):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    for root, dirs, filenames in os.walk(search_dir):
        for filename in filenames:
            filepath = os.path.join(root, filename)
            if request.search_filename and request.search_filename not in filename:
                continue
            if request.search_content:
                try:
                    with open(filepath, "r") as file:
                        content = file.read()
                        if request.search_content not in content:
                            continue
                except Exception as e:
                    print(f"Error reading file {filepath}: {e}")
                    continue
            files.append(filepath)

    return {"files": files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)