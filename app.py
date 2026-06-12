
from fastapi import FastAPI, status,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from pydantic_core import PydanticCustomError
from starlette.responses import JSONResponse
from schemas.base import ErrorResponseBase
from exceptions.base import AppException
from routes.v1.auth import route as auth_route
from routes.webpage.webpage import router as page_route
from handler import *

app = FastAPI(title="Authentication")

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# @app.exception_handler(RequestValidationError)
# async def pydantic_exception_handler(
#         request:Request,
#         exception:RequestValidationError
# ):
#     from core.logger import logger
#     logger.error(exception.errors())
#     return JSONResponse(
#         status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
#         content=ErrorResponseBase(
#             msg="Validation Failed",
#             code=status.HTTP_422_UNPROCESSABLE_CONTENT,
#             error=exception.errors(),
#         ).model_dump()
#     )
#
# @app.exception_handler(AppException)
# async def exception_handler(
#         request:Request,
#         exception:AppException
# ):
#     return JSONResponse(
#         status_code=exception.status_code,
#         content=ErrorResponseBase(
#         msg=exception.msg,
#         error=exception.error,
#         code=exception.status_code
#     ).model_dump())

@app.get("/", status_code=status.HTTP_200_OK)
def home():
    return {
        'msg':"Hello, I am good! How are you?🐼🐼"
    }

@app.get("/health", status_code=status.HTTP_200_OK)
async def health():
    response = {
        "greet": "welcome to authentication"
    }
    return response

app.include_router(auth_route)
app.include_router(page_route)

# ``````````````EXCEPTION HANDLER````````````````
app.add_exception_handler(
    PydanticCustomError,
    pydantic_exception_handler
)

app.add_exception_handler(
    AppException,
    app_exception_handler
)
# ```````````````````````````````````````````````

