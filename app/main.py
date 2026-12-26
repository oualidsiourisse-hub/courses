import logging
import psycopg
import os
from fastapi import FastAPI
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

logger = logging.getLogger(__name__)

class Item(BaseModel):
    name: str

app = FastAPI()
Instrumentator().instrument(app).expose(app)

DATABASE_URL = os.environ["DATABASE_URL"]

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/version")
async def get_version():
    return {"version": "3.3"}

@app.get("/items")
async def list_items():
    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute("SELECT id, name FROM items").fetchall()
    return [{"id": row[0], "name": row[1]} for row in rows]

@app.post("/items", status_code=201)
def create_item(item: Item):
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute("INSERT INTO items (name) VALUES (%s) RETURNING id, name",
                           (item.name,),).fetchone()
    return {"id": row[0], "name": row[1]}