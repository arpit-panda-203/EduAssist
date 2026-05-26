from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List
import os, shutil

from app.chatbot import get_answer, clear_vectorstore_cache

# App 
app = FastAPI(title="EduAssist Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)



#Serve Frontend 
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["Cross-Origin-Embedder-Policy"] = "unsafe-none"
        response.headers["Cross-Origin-Opener-Policy"] = "unsafe-none"
        return response

app.add_middleware(SecurityHeadersMiddleware)
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/app", response_class=HTMLResponse)
def serve_frontend():
    with open(os.path.join(FRONTEND_DIR, "index.html"), encoding='utf-8') as f:
        content = f.read()
    response = HTMLResponse(content=content)
    response.headers["Cross-Origin-Embedder-Policy"] = "unsafe-none"
    response.headers["Cross-Origin-Opener-Policy"] = "unsafe-none"
    return response
# WebSocket Manager 
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# Routes
class ChatRequest(BaseModel):
    question: str

@app.get("/")
def root():
    return {"message": "EduAssist backend is running"}

@app.post("/chat")
def chat(request: ChatRequest):
    answer = get_answer(request.question)
    return {"answer": answer}

@app.websocket("/ws/groupchat")
async def groupchat(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(data)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(
            '{"user":"🔔","text":"A user left the chat","type":"system"}'
        )

# File Management 
NOTES_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(NOTES_DIR, exist_ok=True)

@app.post("/upload-notes")
def upload_notes(file: UploadFile = File(...)):
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(DATA_DIR, exist_ok=True)
    file_path = os.path.join(DATA_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"message": "Uploaded and ready for indexing"}

@app.get("/notes")
def get_notes():
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    return {"notes": os.listdir(DATA_DIR)}

@app.get("/download-note/{filename}")
def download_note(filename: str):
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    file_path = os.path.join(DATA_DIR, filename)
    return FileResponse(file_path, filename=filename)

@app.delete("/delete-note/{filename}")
def delete_note(filename: str):
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    file_path = os.path.join(DATA_DIR, filename)

    if ".." in filename or "/" in filename or "\\" in filename:
        return {"error": "Invalid filename"}

    if not os.path.exists(file_path):
        return {"error": "File not found"}

    try:
        os.remove(file_path)
    except Exception as e:
        return {"error": f"Failed to delete file: {str(e)}"}

    from app.rag import build_vectorstore
    try:
        build_vectorstore()
        clear_vectorstore_cache()
        return {"message": f"✅ {filename} deleted and index rebuilt"}
    except Exception as e:
        return {"message": f"⚠️ {filename} deleted but rebuild failed: {str(e)}"}

@app.get("/rebuild-index")
def rebuild_index():
    from app.rag import build_vectorstore
    try:
        build_vectorstore()
        clear_vectorstore_cache()
        return {"message": "Index rebuilt successfully"}
    except Exception as e:
        return {"error": f"Rebuild failed: {str(e)}"}

@app.get("/videos")
def get_videos():
    return {
        "videos": [
            {"title": "Deadlock in OS", "subject": "OS", "url": "https://www.youtube.com/embed/rWFH6PLOIEI?origin=https://hydration-reseal-fidgety.ngrok-free.dev"},
            {"title": "Process Scheduling", "subject": "OS", "url": "https://www.youtube.com/embed/2h3eWaPx8SA?origin=https://hydration-reseal-fidgety.ngrok-free.dev"},
            {"title": "DBMS Normalization", "subject": "DBMS", "url": "https://www.youtube.com/embed/GFQaEYEc8_8?origin=https://hydration-reseal-fidgety.ngrok-free.dev"},
            {"title": "SQL Basics", "subject": "DBMS", "url": "https://www.youtube.com/embed/HXV3zeQKqGY?origin=https://hydration-reseal-fidgety.ngrok-free.dev"},
            {"title": "CN Basics", "subject": "CN", "url": "https://www.youtube.com/embed/qiQR5rTSshw?origin=https://hydration-reseal-fidgety.ngrok-free.dev"},
            {"title": "OOPS Concepts", "subject": "OOPS", "url": "https://www.youtube.com/embed/SiBw7os-_zI?origin=https://hydration-reseal-fidgety.ngrok-free.dev"}
        ]
    }