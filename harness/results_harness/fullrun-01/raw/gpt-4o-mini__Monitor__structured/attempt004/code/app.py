from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
from typing import List, Optional

app = FastAPI()

class ProcessResponse(BaseModel):
    processId: int
    processString: str

class MonitorRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

@app.post("/monitor/commands", response_model=List[ProcessResponse])
async def monitor_commands(request: MonitorRequest):
    try:
        # Prepare the command to run
        if request.filter_flags:
            command = ["ps"] + request.filter_flags.split()  # Split flags into a list
        else:
            command = ["ps", "aux"]

        # Execute the command
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        output = result.stdout.strip().splitlines()

        # Skip the header and filter processes
        processes = []
        for line in output[1:]:  # Skip the header
            parts = line.split(None, 10)  # Split into at most 11 parts
            if len(parts) < 11:
                continue  # Skip lines that don't have enough parts
            pid = int(parts[1])  # The second column is the PID
            process_string = parts[10]  # The command string is the 11th part
            if re.search(request.command_regex, process_string):
                processes.append(ProcessResponse(processId=pid, processString=process_string))

        return processes

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="Error executing command")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)