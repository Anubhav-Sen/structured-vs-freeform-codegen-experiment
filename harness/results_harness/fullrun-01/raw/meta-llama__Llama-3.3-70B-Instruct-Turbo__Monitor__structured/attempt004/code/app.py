import subprocess
import re
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

class ProcessResponse(BaseModel):
    processId: int
    processString: str

@app.post("/monitor/commands")
async def get_processes(request: ProcessRequest):
    if request.filter_flags is None:
        ps_command = ["ps", "aux"]
    else:
        ps_command = ["ps"] + request.filter_flags.split()

    try:
        output = subprocess.check_output(ps_command).decode("utf-8")
    except subprocess.CalledProcessError as e:
        return Response(content="Error running ps command", status_code=500)

    lines = output.splitlines()[1:]  # skip header row
    processes = []
    for line in lines:
        columns = line.split()
        pid = int(columns[1])  # PID is the second column
        command_string = " ".join(columns[3:])  # command string starts from the 4th column
        if re.search(request.command_regex, command_string):
            processes.append(ProcessResponse(processId=pid, processString=command_string))

    return processes

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)