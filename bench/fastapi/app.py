"""Baseline app for bench/: the same two endpoints as examples/hello.

Handlers are `async def` (nothing blocks), and the server runs with uvloop and httptools
(`fastapi[standard]`), the fastest stock setup.
"""
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class Greeting(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class Hello(BaseModel):
    message: str
    length: int


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/hello", status_code=201)
async def hello(greeting: Greeting) -> Hello:
    message = f"Hello, {greeting.name}"
    return Hello(message=message, length=len(message))
