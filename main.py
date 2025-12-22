from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi import Depends, FastAPI, HTTPException, Query
from pathlib import Path
from fastapi.templating import Jinja2Templates
from sqlmodel import select
from typing import List
from fastapi.responses import StreamingResponse
from docx_gen import create_schedule_docx # Импортируем нашу функцию
from sqlmodel import select
from authx import AuthX, AuthXConfig, RequestToken
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi import Form, status # Import status
from sqlmodel import SQLModel, Field
from database.db import router, SessionDep, School_class, SiteSettings # Импортируем отсюда



app = FastAPI()
app.include_router(router=router)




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


@app.get("/download/docx")
async def download_docx(session: SessionDep):
    # 1. Получаем все данные из базы
    statement = select(School_class)
    classes = session.exec(statement).all()
    
    if not classes:
        raise HTTPException(status_code=404, detail="База данных пуста")

    # 2. Генерируем DOCX в памяти
    docx_file = create_schedule_docx(classes)

    # 3. Отдаем файл пользователю
    filename = "schedule.docx"
    return StreamingResponse(
        docx_file,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )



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