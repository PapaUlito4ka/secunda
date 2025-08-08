from fastapi import HTTPException
from sqlalchemy.orm import Session, aliased
from math import cos, radians

from app import models, schemas


def get_building(db: Session, building_id: int):
    return db.query(models.Building).filter(models.Building.id == building_id).first()


def get_buildings(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Building).offset(skip).limit(limit).all()


def get_organizations_by_building(db: Session, building_id: int):
    return (
        db.query(models.Organization)
        .filter(models.Organization.building_id == building_id)
        .all()
    )


def get_organization(db: Session, org_id: int):
    return (
        db.query(models.Organization).filter(models.Organization.id == org_id).first()
    )


def get_organizations(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Organization).offset(skip).limit(limit).all()


def get_organizations_by_activity(db: Session, activity_id: int):
    return (
        db.query(models.Organization)
        .join(models.organization_activities)
        .filter(models.organization_activities.c.activity_id == activity_id)
        .all()
    )


def get_organizations_by_activity_recursive(db: Session, activity_id: int):
    cte = (
        db.query(models.Activity.id)
        .filter(models.Activity.id == activity_id)
        .cte(name="children", recursive=True)
    )
    cte_alias = aliased(cte, name="c")

    cte_recursive = cte.union_all(
        db.query(models.Activity.id).filter(models.Activity.parent_id == cte_alias.c.id)
    )

    result = db.query(cte_recursive).all()
    activity_ids = [row.id for row in result]

    return (
        db.query(models.Organization)
        .join(models.organization_activities)
        .filter(models.organization_activities.c.activity_id.in_(activity_ids))
        .all()
    )


def get_organizations_by_name(db: Session, name: str, skip: int = 0, limit: int = 100):
    return (
        db.query(models.Organization)
        .filter(models.Organization.name.ilike(f"%{name}%"))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_organizations_nearby(db: Session, lat: float, lon: float, radius: float):
    delta = radius / 111.0
    min_lat = lat - delta
    max_lat = lat + delta

    delta_lon = delta / cos(radians(lat))
    min_lon = lon - delta_lon
    max_lon = lon + delta_lon

    buildings = (
        db.query(models.Building)
        .filter(
            models.Building.latitude.between(min_lat, max_lat),
            models.Building.longitude.between(min_lon, max_lon),
        )
        .all()
    )

    building_ids = [b.id for b in buildings]

    return (
        db.query(models.Organization)
        .filter(models.Organization.building_id.in_(building_ids))
        .all()
    )


def get_organizations_within_area(
    db: Session, min_lat: float, max_lat: float, min_lon: float, max_lon: float
):
    buildings = (
        db.query(models.Building)
        .filter(
            models.Building.latitude.between(min_lat, max_lat),
            models.Building.longitude.between(min_lon, max_lon),
        )
        .all()
    )

    building_ids = [b.id for b in buildings]

    return (
        db.query(models.Organization)
        .filter(models.Organization.building_id.in_(building_ids))
        .all()
    )


def get_activity(db: Session, activity_id: int):
    return db.query(models.Activity).filter(models.Activity.id == activity_id).first()


def get_activities(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Activity).offset(skip).limit(limit).all()


def get_activities_by_level(db: Session, level: int):
    return db.query(models.Activity).filter(models.Activity.level == level).all()


def create_building(db: Session, building: schemas.BuildingCreate):
    db_building = models.Building(**building.dict())
    db.add(db_building)
    db.commit()
    db.refresh(db_building)
    return db_building


def create_organization(db: Session, organization: schemas.OrganizationCreate):
    db_org = models.Organization(
        name=organization.name, building_id=organization.building_id
    )
    db.add(db_org)
    db.commit()
    db.refresh(db_org)

    for phone in organization.phones:
        db_phone = models.PhoneNumber(organization_id=db_org.id, phone=phone.phone)
        db.add(db_phone)

    for activity_id in organization.activity_ids:
        activity = (
            db.query(models.Activity).filter(models.Activity.id == activity_id).first()
        )
        if activity:
            db_org.activities.append(activity)

    db.commit()
    db.refresh(db_org)
    return db_org


def create_activity(db: Session, activity: schemas.ActivityCreate):
    level = 0
    if activity.parent_id:
        parent = (
            db.query(models.Activity)
            .filter(models.Activity.id == activity.parent_id)
            .first()
        )
        if parent:
            level = parent.level + 1
            if level > 2:
                raise HTTPException(
                    status_code=400, detail="Activity nesting level cannot exceed 2"
                )

    db_activity = models.Activity(
        name=activity.name, parent_id=activity.parent_id, level=level
    )
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    return db_activity
