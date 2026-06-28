import subprocess
import re
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessInfo(BaseModel):
    processId: int
    processString: str

class RequestBody(BaseModel):
    filter_flags: Optional[str]
    command_regex: str

@app.post("/monitor/commands")
async def monitor_commands(request_body: RequestBody):
    try:
        # Run the ps command with the provided filter flags
        if request_body.filter_flags:
            ps_command = f"ps {request_body.filter_flags}"
        else:
            ps_command = "ps aux"

        # Execute the ps command and capture the output
        output = subprocess.check_output(ps_command, shell=True).decode("utf-8")

        # Split the output into lines
        lines = output.splitlines()

        # Initialize an empty list to store the process information
        processes = []

        # Iterate over the lines
        for line in lines[1:]:
            # Split the line into columns
            columns = line.split()

            # Extract the PID and command string
            pid = int(columns[0])
            command_string = " ".join(columns[1:])

            # Check if the command string matches the provided regex
            if re.search(request_body.command_regex, command_string):
                # If it matches, add the process information to the list
                processes.append(ProcessInfo(processId=pid, processString=command_string))

        # Return the list of process information
        return processes

    except subprocess.CalledProcessError as e:
        # If the ps command fails, raise an HTTP exception
        raise HTTPException(status_code=500, detail={"code": 1, "message": f"Failed to execute ps command: {e}"})

    except Exception as e:
        # If any other exception occurs, raise an HTTP exception
        raise HTTPException(status_code=500, detail={"code": 2, "message": f"An error occurred: {e}"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)