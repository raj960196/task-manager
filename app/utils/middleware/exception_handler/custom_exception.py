# Standard library imports
import sys
import traceback

# Third-party imports
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import ResponseValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.exc import IntegrityError

# Local application imports
from app.config.settings import app_settings
from app.utils.custom_exception import CustomException
from app.utils.messages.custom_response_messages import get_response_message
from app.utils.helpers.common_functions import extract_message_from_integrity_error
from app.config.logger import logger


class GlobalExceptionMiddleware(BaseHTTPMiddleware):
    """
    Middleware for handling exceptions across all routes.

    This middleware catches various exceptions, logs the errors,
    and returns appropriate JSON responses with status codes.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Handles exceptions and returns a JSON response with a status code.
        """
        try:
            response = await call_next(request)

        except HTTPException as http_exc:
            response = JSONResponse(
                status_code=http_exc.status_code,
                content={
                    "success": False,
                    "message": (
                        str(http_exc.detail)
                        if app_settings.DEBUG
                        else get_response_message("common_message")
                    ),
                },
            )
        except ResponseValidationError as exc:
            logger.error(
                f"A response validation error occurred: {exc} at {exc.__traceback__.tb_lineno}"
            )
            error_details = exc.errors()
            formatted_message = "; ".join(
                f"{err['loc'][-1]}: {err['msg']}" for err in error_details
            )
            if app_settings.DEBUG:
                response = JSONResponse(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    content={
                        "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
                        "message": formatted_message,
                        "data": None,
                    },
                )
            else:
                response = JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                        "message": get_response_message("common_message"),
                        "data": None,
                    },
                )

        except CustomException as custom_exc:
            response = JSONResponse(
                status_code=custom_exc.status_code,
                content={
                    "success": False,
                    "message": custom_exc.message,
                    "status_code": custom_exc.status_code,
                },
            )

        except IntegrityError as ie:
            logger.error(f"Error raised for IntegrityError: {ie.orig}")
            response = JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={
                    "success": False,
                    "message": extract_message_from_integrity_error(
                        str(ie.orig) if ie.orig else str(ie)
                    ),
                    "status_code": status.HTTP_409_CONFLICT,
                },
            )

        except Exception as exception:
            logger.error(f"Exception: {str(exception)}")

            response = JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "message": (
                        str(exception)
                        if app_settings.DEBUG
                        else get_response_message("common_message")
                    ),
                    "error_type": "Exception",
                },
            )

        # CORS Headers
        origin = (
            request.headers.get("origin").rstrip("/")
            if request.headers.get("origin")
            else ""
        )
        if origin in app_settings.get_allowed_origin_settings.get("allow_origins") or "*" in app_settings.get_allowed_origin_settings.get("allow_origins"):
            response.headers["Access-Control-Allow-Origin"] = origin or "*"
        else:
            response.headers["Access-Control-Allow-Origin"] = ""

        return response
