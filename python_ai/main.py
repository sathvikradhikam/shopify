from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agent import Agent
import os

app = FastAPI(title="Shopify AI Mini Agent")


class AskRequest(BaseModel):
    store_id: str
    question: str


@app.post('/ask')
async def ask(req: AskRequest):
    agent = Agent()
    try:
        result = await agent.handle_question(req.store_id, req.question)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
