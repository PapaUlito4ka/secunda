from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app import crud, schemas, models
from app.db import get_db
from app.utils import get_api_key

router = APIRouter(dependencies=[Depends(get_api_key)])


@router.get("/", response_model=List[schemas.Activity])
def read_activities(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Получает список всех видов деятельности
    """
    activities = crud.get_activities(db, skip=skip, limit=limit)
    return activities


@router.get("/{activity_id}", response_model=schemas.Activity)
def read_activity(activity_id: int, db: Session = Depends(get_db)):
    """
    Получает информацию о виде деятельности
    """
    activity = crud.get_activity(db, activity_id=activity_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    return activity


@router.post("/", response_model=schemas.Activity)
def create_activity(
    activity: schemas.ActivityCreate,
    db: Session = Depends(get_db),
):
    """
    Создает новый вид деятельности
    """
    return crud.create_activity(db=db, activity=activity)
