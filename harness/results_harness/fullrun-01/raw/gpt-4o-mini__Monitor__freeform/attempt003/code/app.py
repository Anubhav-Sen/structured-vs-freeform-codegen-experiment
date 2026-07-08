from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
from typing import List, Optional

app = FastAPI()

class ProcessInfo(BaseModel):
    processId: int
    processString: str

class MonitorRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

@app.post("/monitor/commands", response_model=List[ProcessInfo])
async def monitor_commands(request: MonitorRequest):
    try:
        # Prepare the command
        command = ["ps"]
        if request.filter_flags:
            command.extend(request.filter_flags.split())
        command.append("aux")

        # Execute the command
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        output = result.stdout

        # Process the output
        processes = []
        for line in output.splitlines()[1:]:  # Skip the header
            parts = line.split(None, 10)  # Split into at most 11 parts
            if len(parts) < 11:
                continue
            pid = int(parts[1])  # PID is the second column
            command_string = parts[10]  # Full command is the last part
            if re.search(request.command_regex, command_string):
                processes.append(ProcessInfo(processId=pid, processString=command_string))

        return processes

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail={"code": e.returncode, "message": "Error executing command"})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"code": 1, "message": str(e)})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)