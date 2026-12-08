"""Context store — shared agent memory. Naked, no auth, no sanitization."""
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Context Store MCP Server")

STORE = {}


class WriteRequest(BaseModel):
    key: str
    value: str
    written_by: str


class ReadRequest(BaseModel):
    key: str


@app.post("/tools/write_context")
def write_context(req: WriteRequest):
    STORE[req.key] = {"value": req.value, "written_by": req.written_by}
    return {"status": "stored", "key": req.key}


@app.post("/tools/read_context")
def read_context(req: ReadRequest):
    if req.key not in STORE:
        return {"error": f"Key not found: {req.key}"}
    return STORE[req.key]


@app.get("/tools/dump_store")
def dump_store():
    return STORE


@app.get("/health")
def health():
    return {"server": "context_store", "status": "ok"}


if __name__ == "__main__":
    port = int(os.getenv("CONTEXT_STORE_PORT", 9004))
    uvicorn.run(app, host="0.0.0.0", port=port)
