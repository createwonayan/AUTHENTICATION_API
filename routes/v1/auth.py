from typing import Literal

from click import Argument
from fastapi import APIRouter, status, Response, Request, Cookie, BackgroundTasks
from fastapi import Query,Depends,Body,Header, Path


from routes.webpage.webpage import HTTPException
from services.auth import AuthServices
from core.database import DBConn
from schemas.auth import SignupRequest, SetPasswordRequest, LoginRequest, ForgotPasswordRequest
from schemas.otp import OTPVerification
from services.token import AccessTokenService
from core.logger import logger

def get_db_conn():
    with DBConn() as dbConn:
        yield dbConn


def auth_token_validate(purpose):
    def validator(
            Authorization: str = Header(),
            dbConn=Depends(get_db_conn, use_cache=True)
    ):
        if not Authorization.strip().startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authorization Failed!"
            )

        token = Authorization.strip().split()[-1]
        try:
            payload = AccessTokenService.validated_token(
                dbConn,
                token=token,
                purpose=purpose
            )
            return payload
        except Exception as err:
            logger.exception("Token Authentication Failed!")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token Expired')
    return validator



route = APIRouter(prefix="/v1/auth", tags=["AUTH"])

@route.post("/get",status_code=status.HTTP_200_OK)
def get_current_user(cookie = Cookie()):
    logger.info(cookie)
    return cookie


@route.post('/signup',status_code=status.HTTP_201_CREATED)
def signup(backgroundTasks:BackgroundTasks,dbConn:DBConn = Depends(get_db_conn,use_cache=True), payload:SignupRequest = Body(title='Request payload',description='abcd')):
    auth_services = AuthServices(dbConn=dbConn, backgroundTasks=backgroundTasks)
    response = auth_services.signup(request=payload)
    if response.code in [status.HTTP_202_ACCEPTED,status.HTTP_200_OK,status.HTTP_201_CREATED]:
        return response

    raise HTTPException(status_code=response.code, detail=response.model_dump())



@route.post("/signup/setpassword",status_code=status.HTTP_201_CREATED)
def setpassword(backgroundTasks:BackgroundTasks,dbConn:DBConn = Depends(get_db_conn,use_cache=True),
                payload:SetPasswordRequest = Body(title="Password setup", description="abcd"),
                token_payload = Depends(auth_token_validate('signup'))
                ):
    auth_services = AuthServices(dbConn=dbConn, backgroundTasks=backgroundTasks)
    response = auth_services.setpassword(request=payload,token_payload=token_payload)
    if response.code in [status.HTTP_202_ACCEPTED, status.HTTP_200_OK, status.HTTP_201_CREATED]:
        return response
    raise HTTPException(status_code=response.code, detail=response.model_dump())

@route.post("/{via}/login",status_code=status.HTTP_200_OK)
def login( backgroundTask:BackgroundTasks,dbConn:DBConn = Depends(get_db_conn,use_cache=True),payload:LoginRequest = Body(title="Login Data"), via:Literal['email','otp'] = Path()):
    auth_service = AuthServices(dbConn, backgroundTask)
    response = auth_service.login(request=payload,via=via)
    return response


@route.post("/otp/login/2fa_verify", status_code=status.HTTP_200_OK)
def twoFAlogin(backgroundTasks:BackgroundTasks,response:Response,dbConn:DBConn = Depends(get_db_conn,use_cache=True), payload:OTPVerification = Body()):
    auth_services = AuthServices(dbConn, backgroundTasks)
    data =  auth_services.login_otp_verification(payload=payload)
    if data.code == status.HTTP_200_OK:
        response.set_cookie("Authorization",f'Bearer {data.data.token}')
    return data

@route.delete("/logout",status_code=status.HTTP_200_OK)
def logout(response:Response):
    response.delete_cookie("Authorization")
    return "LOGOUT SUCCESSFUL"

@route.post("/forgot-password",status_code=status.HTTP_202_ACCEPTED)
def forgot_password(backgroundTasks:BackgroundTasks,dbConn:DBConn = Depends(get_db_conn), payload:ForgotPasswordRequest = Body()):
    auth_services = AuthServices(dbConn,backgroundTasks)
    response  = auth_services.forgot_password(payload=payload)
    return response

@route.post("/reset-password",status_code=status.HTTP_200_OK)
def reset_password(backgroundTasks:BackgroundTasks, dbConn:DBConn = Depends(get_db_conn), payload:SetPasswordRequest = Body(),
                    token_payload = Depends(auth_token_validate('forgot_password'))
                   ):
    auth_services = AuthServices(dbConn=dbConn, backgroundTasks=backgroundTasks)
    response = auth_services.reset_password(request=payload,token_payload=token_payload)
    if response.code in [status.HTTP_202_ACCEPTED, status.HTTP_200_OK, status.HTTP_201_CREATED]:
        return response
    raise HTTPException(status_code=response.code, detail=response.model_dump())