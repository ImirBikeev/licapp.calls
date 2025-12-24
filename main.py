from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi import Depends, FastAPI, HTTPException, Query
from pathlib import Path
from fastapi.templating import Jinja2Templates
from sqlmodel import select
from typing import List
from fastapi.responses import StreamingResponse
from sqlmodel import select
from authx import AuthX, AuthXConfig, RequestToken
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi import Form, status # Import status
from sqlmodel import SQLModel, Field
from database.db import router, SessionDep, School_class, SiteSettings # Импортируем отсюда
from fastapi.responses import RedirectResponse
from fastapi import WebSocket, WebSocketDisconnect
from typing import List
import json







app = FastAPI(
    docs_url=None,      # Отключает /docs
    redoc_url=None,     # Отключает /redoc
    openapi_url=None    # Отключает /openapi.json (схему API)
)


room_settings = {} # {room_id: {"capacity": 2, "owner": "id"}}

@app.get("/api/get-ice-servers")
async def get_ice_servers():
    # Здесь можно добавить проверку авторизации (Depends(auth.access_token_required))
    return {
        "iceServers": [
            { "urls": "stun:licapp.ru:3478" },
            {
                "urls": "turn:licapp.ru:3478",
                "username": "luser",  # Эти данные теперь скрыты от глаз
                "credential": "lpass" 
            }
        ]
    }





app.include_router(router=router)



class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, room_id: str):
        await websocket.accept()
        if room_id not in self.rooms:
            self.rooms[room_id] = []
        self.rooms[room_id].append(websocket)
        print(f"User joined room {room_id}. Total: {len(self.rooms[room_id])}")

    def disconnect(self, websocket: WebSocket, room_id: str):
        if room_id in self.rooms:
            if websocket in self.rooms[room_id]:
                self.rooms[room_id].remove(websocket)
            if not self.rooms[room_id]:
                del self.rooms[room_id]
        print(f"User left room {room_id}")

    async def broadcast(self, message: dict, room_id: str, exclude: WebSocket):
        if room_id in self.rooms:
            # Превращаем словарь в строку ОДИН раз
            msg_str = json.dumps(message)
            for connection in self.rooms[room_id]:
                if connection != exclude:
                    try:
                        await connection.send_text(msg_str)
                    except:
                        # Если не удалось отправить, значит сокет мертв
                        pass

manager = ConnectionManager()

@app.websocket("/ws/call/{room_id}/{capacity}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, capacity: int):
    # Приводим к верхнему регистру, чтобы 'test' и 'TEST' были одной комнатой
    room_id = room_id.upper()
    
    current_room = manager.rooms.get(room_id, [])
    if len(current_room) >= capacity:
        await websocket.accept()
        await websocket.send_json({"type": "error", "message": "Комната заполнена"})
        await websocket.close()
        return

    await manager.connect(websocket, room_id)
    
    # Отправляем приветствие только самому пользователю
    await websocket.send_json({
        "type": "welcome", 
        "count": len(manager.rooms[room_id])
    })
    
    try:
        while True:
            # Ждем данные (сигналы Offer/Answer/Candidate)
            data = await websocket.receive_text()
            message = json.loads(data)
            # Пересылаем остальным
            await manager.broadcast(message, room_id, exclude=websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id)
    except Exception as e:
        print(f"WS Error: {e}")
        manager.disconnect(websocket, room_id)
config = AuthXConfig(
    JWT_ALGORITHM="HS256",
    JWT_SECRET_KEY="1234",             # Ensure this is identical everywhere
    JWT_TOKEN_LOCATION=["headers", "cookies"],
    JWT_ACCESS_COOKIE_NAME="access_token",
    JWT_ACCESS_COOKIE_PATH="/",       # Обязательно /
    JWT_COOKIE_SECURE=False,          # Должно быть False для http://localhost
    JWT_COOKIE_CSRF_PROTECT=False,    # Обязательно False для простых форм
    JWT_COOKIE_SAMESITE="lax"
)

auth = AuthX(config=config)

auth.handle_errors(app)




app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

title = 'Расписание МОБУ "Лицей"'




@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request, session: SessionDep):
    statement = select(School_class)
    all_classes = session.exec(statement).all()
    
    # Получаем заголовок из базы (или создаем дефолтный)
    settings = session.get(SiteSettings, 1)
    if not settings:
        settings = SiteSettings(id=1, title='Расписание МОБУ "Лицей"')
        session.add(settings)
        session.commit()
        session.refresh(settings)

    return templates.TemplateResponse(
        "index.html", 
        {"request": request, "h1": settings.title, "classes": all_classes}
    )



@app.post("/save_all_classes")
async def save_all_classes(classes: List[School_class], session: SessionDep):
    for item in classes:
        session.merge(item) # merge обновляет по ID или создает новый
    session.commit()
    return {"status": "ok"}


@app.post("/save_class")
async def save_class(sc_class: School_class, session: SessionDep) -> School_class:
    db_class = session.merge(sc_class)
    session.commit()
    session.refresh(db_class)
    return db_class


@app.delete("/delete_class/{class_id}")
async def delete_class(class_id: int, session: SessionDep):
    db_class = session.get(School_class, class_id)
    if not db_class:
        raise HTTPException(status_code=404, detail="Класс не найден")
    session.delete(db_class)
    session.commit()
    return {"ok": True}

@app.post("/create_db_and_tables")
async def create_db_and_tables(sc_class: School_class, session: SessionDep) -> School_class:
    # merge проверяет: если такой ID есть — обновляет, если нет — создает
    db_class = session.merge(sc_class) 
    session.commit()
    session.refresh(db_class)
    return db_class


@app.delete("/delete_db_and_tables/{school_class_id}")
async def delete_db_and_tables(sc_class_id: int, session: SessionDep):
    school_class = session.get(School_class, sc_class_id)
    if not school_class:
        raise HTTPException(status_code=404, detail="Not found")
    session.delete(school_class)
    session.commit()
    return {"ok": True}



@app.post('/api/login')
async def login(username: str = Form(...), password: str = Form(...)):
    if username == "Lubov" and password == "YRZ52T9M":
        token = auth.create_access_token(uid=username)
        
        # Use 303 See Other for POST-to-GET redirects
        response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
        
        # Correct method: set_access_cookies(token, response)
        auth.set_access_cookies(token, response=response)
        
        return response
    
    # Redirect back to login with an error flag
    return RedirectResponse(url="/login?error=1", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=303)
    auth.unset_access_cookies(response) # Удаляет куку access_token
    return response

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

from authx import TokenPayload # Импортируйте это


@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request, session: SessionDep, payload: TokenPayload = Depends(auth.access_token_required)):
    statement = select(School_class)
    all_classes = session.exec(statement).all()
    
    settings = session.get(SiteSettings, 1)
    current_title = settings.title if settings else 'Расписание МОБУ "Лицей"'
    
    return templates.TemplateResponse(
        "admin.html", 
        {"request": request, "h1": "Управление", "classes": all_classes, "site_title": current_title}
    )


@app.post("/save_settings")
async def save_settings(settings: SiteSettings, session: SessionDep):
    # Мы всегда работаем с записью ID=1
    db_settings = session.get(SiteSettings, 1)
    if not db_settings:
        db_settings = SiteSettings(id=1)
    
    db_settings.title = settings.title
    session.add(db_settings)
    session.commit()
    return {"ok": True}



@app.get("/call")
async def get_call_page(request: Request):
    return templates.TemplateResponse("call.html", {"request": request})
