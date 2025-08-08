from pydantic import BaseModel, Field, validator, field_validator
from typing import List, Optional
from decimal import Decimal
import re


class PhoneNumberBase(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        if not re.match(r"^[\d\-\+\(\) ]+$", v):
            raise ValueError("Invalid phone number format")
        return v


class PhoneNumberCreate(PhoneNumberBase):
    pass


class PhoneNumber(PhoneNumberBase):
    id: int

    class Config:
        from_attributes = True


class BuildingBase(BaseModel):
    address: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class BuildingCreate(BuildingBase):
    pass


class Building(BuildingBase):
    id: int

    class Config:
        from_attributes = True


class ActivityBase(BaseModel):
    name: str
    parent_id: Optional[int] = None
    level: Optional[int] = 0


class ActivityCreate(ActivityBase):
    @field_validator("level")
    @classmethod
    def validate_level(cls, v, values):
        if v is not None and (v < 0 or v > 2):
            raise ValueError("Activity level must be between 0 and 2")
        return v


class ActivityUpdate(ActivityBase):
    name: Optional[str] = None
    parent_id: Optional[int] = None


class Activity(ActivityBase):
    id: int

    class Config:
        from_attributes = True


class OrganizationBase(BaseModel):
    name: str
    building_id: int


class OrganizationCreate(OrganizationBase):
    phones: List[PhoneNumberCreate] = []
    activity_ids: List[int] = []


class OrganizationUpdate(OrganizationBase):
    name: Optional[str] = None
    building_id: Optional[int] = None
    phones: Optional[List[PhoneNumberCreate]] = None
    activity_ids: Optional[List[int]] = None


class Organization(OrganizationBase):
    id: int
    phones: List[PhoneNumber] = []
    activities: List[Activity] = []

    class Config:
        from_attributes = True


class OrganizationSearch(BaseModel):
    search: str


class NearbySearch(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    radius: float = Field(default=5.0, gt=0)


class AreaSearch(BaseModel):
    min_lat: float = Field(..., ge=-90, le=90)
    max_lat: float = Field(..., ge=-90, le=90)
    min_lon: float = Field(..., ge=-180, le=180)
    max_lon: float = Field(..., ge=-180, le=180)

    @field_validator("max_lat")
    @classmethod
    def validate_lat(cls, v, values):
        if "min_lat" in values and v < values["min_lat"]:
            raise ValueError("max_lat must be greater than min_lat")
        return v

    @field_validator("max_lon")
    @classmethod
    def validate_lon(cls, v, values):
        if "min_lon" in values and v < values["min_lon"]:
            raise ValueError("max_lon must be greater than min_lon")
        return v


class ActivitySearch(BaseModel):
    activity_id: int
