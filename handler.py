from fastapi.exceptions import RequestValidationError
from starlette import status
from starlette.requests import Request
from starlette.responses import JSONResponse

from exceptions.base import AppException
from schemas.base import ErrorResponseBase



async def pydantic_exception_handler(
        request:Request,
        exception:RequestValidationError
):
    from core.logger import logger
    logger.error(exception.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=ErrorResponseBase(
            msg="Validation Failed",
            code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error=exception.errors(),
        ).model_dump()
    )


async def app_exception_handler(
        request:Request,
        exception:AppException
):
    return JSONResponse(
        status_code=exception.status_code,
        content=ErrorResponseBase(
        msg=exception.msg,
        error=exception.error,
        code=exception.status_code
    ).model_dump())

