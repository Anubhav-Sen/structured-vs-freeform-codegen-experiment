import subprocess
import re
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessRequest(BaseModel):
    filter_flags: Optional[str]
    command_regex: str

class ProcessResponse(BaseModel):
    processId: int
    processString: str

class ErrorResponse(BaseModel):
    code: int
    message: str

@app.post("/monitor/commands", response_model=list[ProcessResponse])
async def monitor_commands(request: Request, process_request: ProcessRequest):
    try:
        ps_command = "ps"
        if process_request.filter_flags:
            ps_command += " " + process_request.filter_flags
        ps_output = subprocess.check_output(ps_command, shell=True).decode("utf-8")
        ps_lines = ps_output.splitlines()[1:]  # skip header row
        processes = []
        for line in ps_lines:
            columns = line.split()
            pid = int(columns[0])  # PID is the first column
            command_string = " ".join(columns[1:])  # command string is the rest of the line
            if re.match(process_request.command_regex, command_string):
                processes.append(ProcessResponse(processId=pid, processString=command_string))
        return processes
    except Exception as e:
        return Response(content={"code": 500, "message": str(e)}, media_type="application/json", status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)