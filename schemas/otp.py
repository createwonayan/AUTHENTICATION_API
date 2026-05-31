from pydantic import BaseModel

class OTPBasedTwoFATokenPayload(BaseModel):
    otp_id:str
    user_id:str
    email:str
    purpose:str

class OTPVerification(BaseModel):
    challenge_token:str
    otp:str