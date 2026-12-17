import os
from pathlib import Path
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = f"sqlite:///{(BASE_DIR / 'data' / 'songi.db').as_posix()}"
(BASE_DIR / "data").mkdir(exist_ok=True)
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), default="새 대화")
    created_at = Column(DateTime, default=datetime.utcnow)

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, index=True)
    role = Column(String(20))
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(100))
    title = Column(String(250))
    due_date = Column(String(30), default="")
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Memory(Base):
    __tablename__ = "memories"
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SONGI AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: Optional[int] = None

class AssignmentCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=250)
    due_date: str = ""

class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

def get_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY가 설정되지 않았어. .env 파일을 확인해 줘.")
    return genai.Client(api_key=api_key)

def memory_context(db):
    items = db.query(Memory).order_by(Memory.id.desc()).limit(20).all()
    return "\n".join(f"- {item.content}" for item in reversed(items))

@app.get("/api/health")
def health():
    configured = bool(os.getenv("GEMINI_API_KEY", "").strip())
    return {"ok": True, "provider": "Google Gemini", "api_key_configured": configured,
            "model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash")}

@app.get("/api/conversations")
def list_conversations():
    db = SessionLocal()
    try:
        rows = db.query(Conversation).order_by(Conversation.id.desc()).all()
        return [{"id": x.id, "title": x.title, "created_at": x.created_at.isoformat()} for x in rows]
    finally:
        db.close()

@app.post("/api/conversations")
def create_conversation():
    db = SessionLocal()
    try:
        row = Conversation()
        db.add(row); db.commit(); db.refresh(row)
        return {"id": row.id, "title": row.title}
    finally:
        db.close()

@app.get("/api/conversations/{conversation_id}/messages")
def get_messages(conversation_id: int):
    db = SessionLocal()
    try:
        rows = db.query(Message).filter_by(conversation_id=conversation_id).order_by(Message.id.asc()).all()
        return [{"id": x.id, "role": x.role, "content": x.content} for x in rows]
    finally:
        db.close()

@app.post("/api/chat")
def chat(req: ChatRequest):
    db = SessionLocal()
    try:
        conversation = None
        if req.conversation_id:
            conversation = db.query(Conversation).filter_by(id=req.conversation_id).first()
        if conversation is None:
            conversation = Conversation(title=req.message[:35])
            db.add(conversation); db.commit(); db.refresh(conversation)

        history = db.query(Message).filter_by(conversation_id=conversation.id).order_by(Message.id.asc()).all()
        memory = memory_context(db)
        system = (
            "너는 SONGI AI라는 한국어 학교 학습 비서야. 친절하고 정확하게 설명해. "
            "학생이 개념을 이해하도록 단계별로 설명하고, 모르는 내용은 모른다고 말해. "
            "과제 작성은 학생이 직접 이해하고 수정할 수 있도록 구조와 근거를 제시해. "
            "출처를 확인하지 못했으면 출처를 지어내지 마. "
            "기억 정보는 참고하되 사용자의 현재 요청을 우선해.\n"
            f"[사용자 기억]\n{memory or '(저장된 기억 없음)'}"
        )
        contents = []
        for item in history[-16:]:
            contents.append(types.Content(
                role="user" if item.role == "user" else "model",
                parts=[types.Part.from_text(text=item.content)]
            ))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=req.message)]))

        client = get_client()
        model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0.7,
                max_output_tokens=4096
            )
        )
        answer = response.text or "응답을 생성하지 못했어. 다시 시도해 줘."
        db.add(Message(conversation_id=conversation.id, role="user", content=req.message))
        db.add(Message(conversation_id=conversation.id, role="assistant", content=answer))
        if conversation.title == "새 대화":
            conversation.title = req.message[:35]
        db.commit()
        return {"conversation_id": conversation.id, "answer": answer}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Gemini API 요청 실패: {str(exc)[:500]}")
    finally:
        db.close()

@app.get("/api/assignments")
def list_assignments():
    db = SessionLocal()
    try:
        rows = db.query(Assignment).order_by(Assignment.completed.asc(), Assignment.due_date.asc()).all()
        return [{"id": x.id, "subject": x.subject, "title": x.title, "due_date": x.due_date, "completed": x.completed} for x in rows]
    finally:
        db.close()

@app.post("/api/assignments")
def add_assignment(req: AssignmentCreate):
    db = SessionLocal()
    try:
        row = Assignment(subject=req.subject, title=req.title, due_date=req.due_date)
        db.add(row); db.commit(); db.refresh(row)
        return {"id": row.id, "subject": row.subject, "title": row.title, "due_date": row.due_date, "completed": row.completed}
    finally:
        db.close()

@app.patch("/api/assignments/{assignment_id}")
def toggle_assignment(assignment_id: int):
    db = SessionLocal()
    try:
        row = db.query(Assignment).filter_by(id=assignment_id).first()
        if not row:
            raise HTTPException(404, "과제를 찾을 수 없어.")
        row.completed = not row.completed
        db.commit()
        return {"id": row.id, "completed": row.completed}
    finally:
        db.close()

@app.delete("/api/assignments/{assignment_id}")
def delete_assignment(assignment_id: int):
    db = SessionLocal()
    try:
        row = db.query(Assignment).filter_by(id=assignment_id).first()
        if not row:
            raise HTTPException(404, "과제를 찾을 수 없어.")
        db.delete(row); db.commit()
        return {"ok": True}
    finally:
        db.close()

@app.get("/api/memories")
def list_memories():
    db = SessionLocal()
    try:
        rows = db.query(Memory).order_by(Memory.id.desc()).all()
        return [{"id": x.id, "content": x.content} for x in rows]
    finally:
        db.close()

@app.post("/api/memories")
def add_memory(req: MemoryCreate):
    db = SessionLocal()
    try:
        row = Memory(content=req.content)
        db.add(row); db.commit(); db.refresh(row)
        return {"id": row.id, "content": row.content}
    finally:
        db.close()

@app.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int):
    db = SessionLocal()
    try:
        row = db.query(Memory).filter_by(id=memory_id).first()
        if not row:
            raise HTTPException(404, "기억을 찾을 수 없어.")
        db.delete(row); db.commit()
        return {"ok": True}
    finally:
        db.close()

app.mount("/", StaticFiles(directory=BASE_DIR / "frontend", html=True), name="frontend")
