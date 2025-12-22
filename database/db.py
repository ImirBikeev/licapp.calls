from typing import Annotated
from fastapi import Depends
from sqlmodel import Field, Session, SQLModel, create_engine, select
from fastapi import APIRouter

# ПРОВЕРКА: Если таблица уже есть в реестре — удаляем её перед определением класса
if "sitesettings" in SQLModel.metadata.tables:
    SQLModel.metadata.remove(SQLModel.metadata.tables["sitesettings"])
if "school_class" in SQLModel.metadata.tables:
    SQLModel.metadata.remove(SQLModel.metadata.tables["school_class"])

class School_class(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    first_lesson: str = Field(default="", index=True)
    second_lesson: str = Field(default="", index=True)
    third_lesson: str = Field(default="", index=True)
    fourth_lesson: str = Field(default="", index=True)
    fifth_lesson: str = Field(default="", index=True)
    sixth_lesson: str = Field(default="", index=True)
    seventh_lesson: str = Field(default="", index=True)
    eighth_lesson: str = Field(default="", index=True)

class SiteSettings(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}
    id: int | None = Field(default=1, primary_key=True)
    title: str = Field(default='Расписание МОБУ "Лицей"')

sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]

router = APIRouter()
router.prefix = "/db"

@router.on_event("startup")
def on_startup():
    create_db_and_tables()