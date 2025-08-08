import math
import os
from typing import List

from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session, aliased
from starlette import status

from app import models


API_KEY = os.getenv("API_KEY", "secret-key")
API_KEY_NAME = "X-API-Key"

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def get_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Could not validate API key"
        )
    return api_key
