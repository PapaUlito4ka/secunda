from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app import crud, schemas, models
from app.db import get_db
from app.utils import get_api_key

router = APIRouter(dependencies=[Depends(get_api_key)])


@router.get("/", response_model=List[schemas.Building])
def read_buildings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Получает список всех зданий
    """
    buildings = crud.get_buildings(db, skip=skip, limit=limit)
    return buildings


@router.get("/{building_id}", response_model=schemas.Building)
def read_building(
    building_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)
):
    """
    Получает информацию о здании
    """
    building = crud.get_building(db, building_id=building_id)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return building


@router.post("/", response_model=schemas.Building)
def create_building(building: schemas.BuildingCreate, db: Session = Depends(get_db)):
    """
    Создает новую запись о здании
    """
    return crud.create_building(db=db, building=building)
