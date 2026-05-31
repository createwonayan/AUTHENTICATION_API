from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import  Optional, Literal,Any,List,Dict,Union

# EMAIL VALIDATION required.

class ResponseBase(BaseModel):
    msg:str
    success:bool
    code:int
    error:Optional[str] = None

class SignupRequest(BaseModel):

    first_name: str = Field(
        description="User first name"
    )

    last_name: str = Field(
        description="User last name"
    )

    role_type: Optional[Literal[
        'user',
        'admin',
        'guest',
        'other'
    ]] = Field(
        default='user',
        description="User role"
    )

    email: str = Field(
        description="User email ID"
    )

    country_cd: str = Field(
        default='+91',
        description="Country code",
        pattern=r"^\+\d{2}$"
    )

    phone: str = Field(
        description="10 digit phone number",
        pattern=r"^\d{10}$"
    )

    @field_validator(
        'first_name',
        'last_name'
    )
    @classmethod
    def validate_name(cls, v):

        if not v.strip():
            raise ValueError(
                "Name cannot be empty"
            )

        return v.strip()

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):

        if len(v) != 10:
            raise ValueError(
                "Phone number must be exactly 10 digits"
            )
        return v

class SignUpData(BaseModel):
    email: str
    email_verification_required: bool = True

class SignupResponse(ResponseBase):
    data:Union[SignUpData,None]

#--------------LOGIN-------------
class LoginByEmail(BaseModel):
    email:str

class LoginByPhone(BaseModel):
    country_cd:str
    phone:str

class LoginByUserId(BaseModel):
    user_id:str

class LoginRequest(BaseModel):
    credential:Union[LoginByEmail,LoginByUserId,LoginByPhone]
    password:str

#~~~~~~~~~~~~~RESPONSE~~~~~~~~~~
class LoginSessionData(BaseModel):
    token:str
    is_2fa_required:bool


class LoginResponse(ResponseBase):
    data:Union[LoginSessionData,None]
# ~~~~~~~~~~~~~RESPONSE~~~~~~~~~~
#----------------------------------

# Login Payloads
class TwoFAResponseData(BaseModel):
    '''
    2FA Authentication
    '''
    token:str
    expire_at:str
class SetPasswordRequest(BaseModel):
    new_password:str
    confirm_new_password:str

class SetPasswordResponse(ResponseBase):
    user_id:str
    email:str

class ForgotPasswordRequest(BaseModel):
    credential:Union[LoginByEmail,LoginByUserId,LoginByPhone]

class ForgotPasswordResponse(ResponseBase):
    msg:str = "If an account exists for this email, a password reset link has been sent."
    success:bool = True
    code:int = 202
