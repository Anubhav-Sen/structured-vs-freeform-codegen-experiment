import subprocess
import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessInfo(BaseModel):
    processId: int
    processString: str

class RequestBody(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

@app.post("/monitor/commands")
async def monitor_commands(body: RequestBody):
    try:
        if body.filter_flags is None:
            ps_command = ["ps", "aux"]
        else:
            ps_command = ["ps"] + body.filter_flags.split()

        output = subprocess.check_output(ps_command).decode("utf-8")
        lines = output.splitlines()[1:]  # skip header row

        processes = []
        for line in lines:
            columns = line.split()
            if len(columns) > 10:  # ensure we have enough columns
                pid = int(columns[1])  # PID is the second column
                command_string = " ".join(columns[10:])  # command string starts from the 11th column
                if re.search(body.command_regex, command_string):
                    processes.append({"processId": pid, "processString": command_string})

        return processes

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"Failed to run ps command: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)