from typing import Literal, Optional
from pydantic import BaseModel, Field

class TokenPayload(BaseModel):
    token_id:str
    purpose:str

class PasswordSetupRequestTokenPayload(BaseModel):
    token_id:str
    email: str
    user_id: str
    purpose: Literal['signup',"login", "forgot_password"]

class TwoFactorAuthenticationTokenPayload(BaseModel):
    token_id:str
    email: str
    user_id: str
    purpose: Literal[
        "signup",
        "login",
        "forgot_password",
        "twofa"
    ]

class LoginSessionTokenPayload(TokenPayload):
    user_id:str
    email:str

class LinkBasedTwoFATokenPayload(TokenPayload):
    user_id:str
    email:str
class ForgetPasswordTokenPayload(TokenPayload):
    user_id:str
    email:str

