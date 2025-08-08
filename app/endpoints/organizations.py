from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import crud, schemas, models
from app.db import get_db
from app.utils import get_api_key

router = APIRouter(dependencies=[Depends(get_api_key)])


@router.get("/", response_model=List[schemas.Organization])
def read_organizations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Получает список всех организаций
    """
    organizations = crud.get_organizations(db, skip=skip, limit=limit)
    return organizations


@router.get("/{org_id}", response_model=schemas.Organization)
def read_organization(org_id: int, db: Session = Depends(get_db)):
    """
    Получает информацию об организации
    """
    organization = crud.get_organization(db, org_id=org_id)
    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return organization


@router.post("/", response_model=schemas.Organization)
def create_organization(
    organization: schemas.OrganizationCreate, db: Session = Depends(get_db)
):
    """
    Создает новую запись об организации
    """
    return crud.create_organization(db=db, organization=organization)


@router.get("/search/by-name", response_model=List[schemas.Organization])
def search_organizations(
    search: str, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
):
    """
    Ищет организации по названию (частичное совпадение)
    """
    organizations = crud.get_organizations_by_name(
        db, name=search, skip=skip, limit=limit
    )
    if not organizations:
        raise HTTPException(
            status_code=404,
            detail="No organizations found matching the search criteria",
        )
    return organizations


@router.get(
    "/search/by-building/{building_id}", response_model=List[schemas.Organization]
)
def get_organizations_by_building(building_id: int, db: Session = Depends(get_db)):
    """
    Получает список всех организаций, находящихся в конкретном здании
    """
    organizations = crud.get_organizations_by_building(db, building_id=building_id)
    if not organizations:
        raise HTTPException(
            status_code=404, detail="No organizations found in this building"
        )
    return organizations


@router.get(
    "/search/by-activity/{activity_id}", response_model=List[schemas.Organization]
)
def get_organizations_by_activity(activity_id: int, db: Session = Depends(get_db)):
    """
    Получает список всех организаций, относящихся к указанному виду деятельности
    """
    organizations = crud.get_organizations_by_activity(db, activity_id=activity_id)
    if not organizations:
        raise HTTPException(
            status_code=404, detail="No organizations found for this activity"
        )
    return organizations


@router.get(
    "/search/by-activity-recursive/{activity_id}",
    response_model=List[schemas.Organization],
)
def get_organizations_by_activity_recursive(
    activity_id: int, db: Session = Depends(get_db)
):
    """
    Ищет организации по указанному виду деятельности и всем его подкатегориям
    """
    organizations = crud.get_organizations_by_activity_recursive(
        db, activity_id=activity_id
    )
    if not organizations:
        raise HTTPException(
            status_code=404,
            detail="No organizations found for this activity and its subcategories",
        )
    return organizations


@router.get("/search/nearby", response_model=List[schemas.Organization])
def get_organizations_nearby(
    lat: float, lon: float, radius: float = 5.0, db: Session = Depends(get_db)
):
    """
    Ищет организации в заданном радиусе от указанной точки
    """
    organizations = crud.get_organizations_nearby(db, lat=lat, lon=lon, radius=radius)
    return organizations


@router.get("/search/within", response_model=List[schemas.Organization])
def get_organizations_within_area(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    db: Session = Depends(get_db),
):
    """
    Ищет организации в заданной прямоугольной области
    """
    organizations = crud.get_organizations_within_area(
        db, min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon
    )
    return organizations
