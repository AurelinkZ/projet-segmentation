import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel
import json
import os

FILE_PATH = "donnee.json"

class DummyStorage(BaseModel):
    count: int = 0
    message: str = "Message par défaut"

dummy_storage = DummyStorage()

class MessageUpdate(BaseModel):
    message: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.path.exists(FILE_PATH) and os.path.getsize(FILE_PATH) > 0:
        with open("donnee.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            dummy_storage.count = data.get("count", 0)
            dummy_storage.message = data.get("message", "Message par défaut")
    yield
    with open("donnee.json", "w", encoding="utf-8") as f:
        json.dump(dummy_storage, f, ensure_ascii=False, indent=4)

app = FastAPI(lifespan=lifespan)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/hello_world")
def hello_world():
    return {"message": "Hello World", "date": datetime.datetime.now()}

@app.get("/state")
def get_state():
    return dummy_storage

@app.post("/state/message")
def post_message(message: MessageUpdate):
    dummy_storage.count +=1
    dummy_storage.message = message