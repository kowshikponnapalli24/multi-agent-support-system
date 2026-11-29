from uuid import uuid4
import sqlite3
from fastapi import APIRouter, HTTPException, Depends
from app.schemas import ChatRequest, ChatResponse, DocumentRequest, RegisterRequest, LoginRequest
from app.graph.workflow import run_support_workflow
from app.agents.nodes import knowledge_base
from app.auth import hash_password, verify_password, create_access_token, get_current_user
from app.db import create_user, get_user, create_conversation, get_conversation, add_message, get_messages, list_conversations

router = APIRouter()

@router.post("/auth/register")
def register(request: RegisterRequest):
    try:
        user = create_user(request.email, hash_password(request.password))
        return {"message": "Account created", "user": user}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

@router.post("/auth/login")
def login(request: LoginRequest):
    user = get_user(request.email)
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    try:
        token = create_access_token(user["id"], user["email"])
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return {"access_token": token, "token_type": "bearer", "user": {"id": user["id"], "email": user["email"]}}

@router.get("/auth/me")
def me(user=Depends(get_current_user)):
    return user

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user=Depends(get_current_user)):
    session_id = request.session_id or str(uuid4())
    conversation = get_conversation(session_id, user["id"])
    if request.session_id and not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found for this account")
    if not conversation:
        create_conversation(session_id, user["id"])
    history = get_messages(session_id)
    try:
        result = run_support_workflow(request.message, history)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI workflow failed: {exc}")
    add_message(session_id, "user", request.message)
    add_message(session_id, "assistant", result["answer"], result["agent"], result["sources"])
    return ChatResponse(session_id=session_id, answer=result["answer"], agent=result["agent"],
                        sources=result["sources"], retrieval={k:v for k,v in result["retrieval"].items() if k != "candidates"})

@router.get("/sessions")
def sessions(user=Depends(get_current_user)):
    return {"conversations": list_conversations(user["id"])}

@router.get("/sessions/{session_id}")
def get_session(session_id: str, user=Depends(get_current_user)):
    if not get_conversation(session_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"session_id": session_id, "messages": get_messages(session_id, limit=500)}

@router.get("/knowledge/search")
def verify_retrieval(q: str, top_k: int = 4, user=Depends(get_current_user)):
    if not q.strip():
        raise HTTPException(status_code=422, detail="Query cannot be empty")
    return knowledge_base.search(q, top_k=max(1, min(top_k, 10)))

@router.post("/knowledge")
def add_knowledge(request: DocumentRequest, user=Depends(get_current_user)):
    try:
        count = knowledge_base.add_text(request.text, request.source)
        return {"message": "Knowledge added and index rebuilt", "total_chunks_indexed": count}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@router.post("/knowledge/reindex")
def reindex_knowledge(user=Depends(get_current_user)):
    try:
        count = knowledge_base.rebuild()
        return {"message": "Knowledge index rebuilt", "chunks_indexed": count}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
