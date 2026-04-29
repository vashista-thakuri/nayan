"""Memory endpoints — search, store, delete."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from nayan.memory.vector_store import delete_memory, search_memory, store_memory

router = APIRouter()


class StoreRequest(BaseModel):
    text: str
    category: str = "general"


class StoreResponse(BaseModel):
    id: str


@router.post("/store", response_model=StoreResponse)
async def store(req: StoreRequest):
    try:
        doc_id = store_memory(req.text, metadata={"category": req.category})
        return StoreResponse(id=doc_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/search")
async def search(q: str, top_k: int = 5):
    results = search_memory(q, top_k=top_k)
    # Convert ChromaDB 'distance' to similarity 'score' (cosine: score = 1 - distance)
    for r in results:
        if "distance" in r:
            r["score"] = round(1 - r.pop("distance"), 4)
    return {"results": results}


@router.delete("/{memory_id}")
async def delete(memory_id: str):
    if delete_memory(memory_id):
        return {"deleted": True}
    raise HTTPException(status_code=404, detail="Memory not found.")
