from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.utils import get_api_key


class ValidateAPIKeyMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):
        api_key = request.headers.get("X-API-Key")
        await get_api_key(api_key)

        response = await call_next(request)

        return response
