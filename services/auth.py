from core.database import DBConn
from schemas.auth import SignupRequest, SignupResponse, SignUpData, ForgotPasswordRequest, ForgotPasswordResponse
from schemas.auth import SetPasswordRequest, SetPasswordResponse
from schemas.auth import LoginRequest,LoginResponse,LoginSessionData
from schemas.auth import LoginByEmail,LoginByUserId,LoginByPhone
from schemas.token import LoginSessionTokenPayload, TwoFactorAuthenticationTokenPayload
from schemas.otp import OTPBasedTwoFATokenPayload, OTPVerification
from uuid import uuid4
from time import time
from repositories.user_repository import UserRepository
from core.logger import logger
from .mail import EmailServices
from .token import AccessTokenService
from .otp import OTPServices
from fastapi import status
from psycopg2.errors import UniqueViolation
from utils.hashing import hashSecrets,matchSecrets
from fastapi import BackgroundTasks

class AuthServices:
    def __init__(self,dbConn:DBConn, backgroundTasks:BackgroundTasks):
        self._dbConn = dbConn
        self._emailServices = EmailServices()
        self._backgroundTask = backgroundTasks
    def signup(self,*,request:SignupRequest):
        '''

        :param request:
        :return:
        '''
        logger.info("SignUp process start")
        # Pydantic -> Dict
        request_data = request.model_dump()
        # add UUID
        request_data['uuid'] = str(uuid4())
        # Randomly unique user_id generate
        user_id = request_data['user_id'] =  ( f"{request.first_name[:1].upper()}"
                                    f"{request.last_name[:1].upper()}"
                                    f"{str(int(time() * 1000))[-8:]}")

        # add token id
        token_id = request_data['token_id'] = str(uuid4())

        # response variable
        logger.info(f"Signup request received :: email={request.email}")
        user_email = request.email
        user_phone = request.phone
        try:
            response = UserRepository.check_user_status(self._dbConn,email=user_email,phone=user_phone)
            if not response:
                logger.error("query produced no result")
                raise ValueError("query produced no result")

            # check user status ['ACTIVE','NEW_USER', 'PENDING']
            user_status = response[-1]
            logger.info(f'User Status:{user_status}')
            match user_status:
                case 'ACTIVE':
                    raise UniqueViolation("User already registered.")

                case 'PENDING' | 'NEW_USER':
                    total_rows_affected = UserRepository.add_to_pending_user_details(self._dbConn, **request_data)
                    if not total_rows_affected and total_rows_affected == 0:
                        logger.error("User can not inserted.")
                        raise ValueError("query produced no result")
                    # generate token
                    jwt_token = AccessTokenService.create_for_set_password(dbConn=self._dbConn,token_id=token_id, email=user_email, user_id=user_id, purpose='signup')
                    if not jwt_token:
                        raise ValueError("Token Generation Failed!")
                    self._emailServices.send_set_password_email(token=jwt_token, email=user_email)
                case _:
                    raise ValueError("Unknown User Status")


        except UniqueViolation as err:
            logger.exception("User already exist")
            self._dbConn.rollback()
            return SignupResponse(
                error= str(err.args[0]),
                msg="User exist with same email/phone.",
                success=False,
                code=status.HTTP_409_CONFLICT,
                data = None
            )
        except Exception as err:
            logger.exception("Signup process failed")
            self._dbConn.rollback()
            return SignupResponse(
                msg="Internal Server error",
                success=False,
                code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                data= None
            )
        else:
            self._dbConn.commit()
            return SignupResponse(
                msg="Verification email sent. Please verify your email and set your password.",
                success=True,
                code=status.HTTP_201_CREATED,
                data=SignUpData(
                    email=request.email,
                    email_verification_required=True
                )
            )

    def setpassword(self,*,request:SetPasswordRequest,token_payload:dict):
        decode_data = token_payload
        password=request.new_password
        confirm_password = request.confirm_new_password
        logger.info("")
        if not password or not confirm_password or password != confirm_password:
            logger.error("Password and confirm password not matching")
            raise ValueError("Password not matched")
        # password hashing
        hash_password = hashSecrets(password)

        # Decoding the token
        token_id = decode_data['token_id']
        try:
            user_data = UserRepository.fetch_pending_user_details(self._dbConn, token_id=token_id)
            user_id, email, first_name, last_name, role_type, country_cd, phone = user_data
            match decode_data['purpose']:
                case 'signup':
                    # STEP 1:
                    # fetching pending user data
                    if not user_data or user_data is None:
                        logger.info("Token Has expired.")
                        raise ValueError("Token Has expired.")
                    # STEP 2: Insert into user_details (PASSWORD setting included)
                    total_rows_affected = UserRepository.final_onboarding(self._dbConn,
                                                    uuid=str(uuid4()),
                                                    user_id=user_id,
                                                    email=email,
                                                    first_name=first_name,
                                                    last_name=last_name,
                                                    role_type=role_type,
                                                    country_cd=country_cd,
                                                    phone=phone,
                                                    hash_password=hash_password
                                                   )
                    if not total_rows_affected or  total_rows_affected == 0:
                        logger.error("User Registration failed")
                        raise ValueError("Registration Failed")

                    rows_affected = AccessTokenService.mark_token_as_used(self._dbConn, token_id=token_id)
                    if not rows_affected or rows_affected == 0:
                        raise ValueError("Token update failed")

                    # sending confirmation of account creation.
                    self._emailServices.account_creation_successful(first_name=first_name, last_name=last_name, email=email, user_id=user_id)

                    # redirect to Login page. (Optional)
                case 'forgot_password':
                    # TODO: FORGET PASSWORD services
                    logger.info("UPCOMING FEATURE ")

                case _:
                    logger.error("Invalid Token!")
                    raise ValueError("Unauthorized Entry")

        except Exception as error:
            logger.exception("Token Unauthorized")
            self._dbConn.rollback()
            return SetPasswordResponse(
                msg="Token Unauthorized",
                code=status.HTTP_401_UNAUTHORIZED,
                success=False,
                user_id='',
                email=''
            )
        else:
            self._dbConn.commit()
            return SetPasswordResponse(
                msg="Password setup successful",
                code=status.HTTP_201_CREATED,
                success=True,
                user_id=user_id,
                email=email
            )

    #--------------------- LOGIN --------------------------
    def login(self,*,request:LoginRequest, via):
        credential = request.credential
        enteredPassword = request.password

        try:
            # Find out how user try to login
            if isinstance(credential,LoginByPhone):
                logger.info("DETECT: Login By Phone")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_phone(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record

            elif isinstance(credential,LoginByEmail):
                logger.info("DETACT: Login By Email")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_email(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record

            elif isinstance(credential,LoginByUserId):
                logger.info("DETACT: Login By UserId")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_user_id(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record
            else:
                logger.error("Credential not in allowed format")
                raise ValueError("Unknown Credential Format")

            if not is_active:
                raise ValueError("Inactive User")

            if not matchSecrets(secret=enteredPassword, hashed_secret=hashed_password):
                raise ValueError("Invalid Credential")
            logger.info("✅Password Verification Successful")
            msg = ""
            token = ""

            match is_2fa_enabled:
                case True:
                    if via == 'token':
                        #XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
                        logger.info("Two Factor Authentication Detected!")
                        # !!!!!!!!!!!!!!!EMAIL_BASED!!!!!!!!!!!!!!!!!
                        twofa_token_payload = TwoFactorAuthenticationTokenPayload(
                            token_id=str(uuid4()),
                            user_id=user_id,
                            email=email,
                            purpose='twofa',
                        )
                        twofa_token = AccessTokenService.create_for_twoFactorAuth(self._dbConn,payload=twofa_token_payload)
                        msg = 'Two Factor Authentication Required! Check Email'
                        if not twofa_token:
                            raise ValueError("Token Generation Failed")

                        BackgroundTasks.add_task(self._emailServices.send_2fa_link(token=twofa_token,user_id=user_id,first_name=first_name,email=email))
                        # !!!!!!!!!!!!!!!EMAIL_BASED!!!!!!!!!!!!!!!!!
                        # XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
                    elif via == 'otp':
                        #!!!!!!!!!!!!!!!!!!OTP BASED!!!!!!!!!!!!!!!!!
                        payload = OTPBasedTwoFATokenPayload(
                            otp_id=str(uuid4()),
                            purpose='login_2fa',
                            user_id=user_id,
                            email=email

                        )
                        otp_length = 4
                        OTP, otp_token = OTPServices.create_for_twoFactorAuth(self._dbConn,payload= payload,otp_length=otp_length)

                        if not OTP and not otp_token:
                            raise ValueError("OTP generation Failed")


                        self._backgroundTask.add_task(self._emailServices.send_2fa_otp,otp=OTP,email=email,purpose='login',exp_at="15 min")
                        token =otp_token
                        msg = "OTP send successful"
                        #!!!!!!!!!!!!!!!!!!OTP BASED!!!!!!!!!!!!!!!!!
                    else:
                        logger.error("Not Found correct medium")
                        raise ValueError("Something went wrong")

                case False:
                # generate token for login
                    session_payload = LoginSessionTokenPayload(
                        token_id=str(uuid4()),
                        user_id=user_id,
                        email=email,
                        purpose='login'
                    )
                    # token creation
                    session_token = AccessTokenService.create_login_session_token(self._dbConn,payload=session_payload)
                    if not session_token:
                        raise ValueError("Token Generation Failed!")

                    token = session_token
                    msg = 'Login Successful'

        except ValueError as error:
            logger.exception(error.args)
            self._dbConn.rollback()
            return LoginResponse(
                msg=str(error.args[0]),
                code=status.HTTP_400_BAD_REQUEST,
                success=False,
                data= None,
                error=str(error.args)
            )

        except Exception as error:
            logger.exception("Something went wrong")
            self._dbConn.rollback()
            return LoginResponse(
                msg=str(error.args[0]),
                code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                data=None,
                error=str(error.args)
            )
        else:
            self._dbConn.commit()
            return LoginResponse(
                msg= msg,
                code=status.HTTP_200_OK,
                success=True,
                data=LoginSessionData(
                    token=token,
                    is_2fa_required=is_2fa_enabled,
                )
            )
    #------------------------------------------------------

    def login_otp_verification(self,*,payload:OTPVerification):
        PURPOSE = 'login_2fa'
        try:
            response_data = OTPServices.verify_otp(self._dbConn, payload=payload, purpose=PURPOSE)
            if not response_data:
                raise ValueError("OTP Verification Failed!")
            payload = LoginSessionTokenPayload(
                token_id=str(uuid4()),
                user_id= response_data['user_id'],
                email = response_data['email'],
                purpose =  'login'

            )
            msg = "TwoFA verification Successful"
            token = AccessTokenService.create_login_session_token(self._dbConn,payload=payload)

        except ValueError as err:
            self._dbConn.rollback()
            return LoginResponse(
                msg=str(err.args[0]),
                success=True,
                code=status.HTTP_400_BAD_REQUEST,
                data= None,
                error= str(err.args)
            )
        except Exception as err:
            self._dbConn.rollback()
            msg = 'OTP verification failed'
            logger.exception("OTP verification failed")
            return LoginResponse(
                msg=msg,
                success=True,
                code=status.HTTP_400_BAD_REQUEST,
                data= None
            )

        else:
            self._dbConn.commit()
            return LoginResponse(
                msg=msg,
                success=True,
                code=status.HTTP_200_OK,
                data= LoginSessionData(
                    token=token,
                    is_2fa_required=True
                )
            )

    def forgot_password(self,*,payload:ForgotPasswordRequest):
        # detact the payload type
        credential = payload.credential
        try:
            # Find out how user try to login
            if isinstance(credential,LoginByPhone):
                logger.info("DETECT: Login By Phone")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_phone(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record

            elif isinstance(credential,LoginByEmail):
                logger.info("DETACT: Login By Email")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_email(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record

            elif isinstance(credential,LoginByUserId):
                logger.info("DETACT: Login By UserId")
                credential_data = credential.model_dump()
                record = UserRepository.get_user_profile_by_user_id(self._dbConn,**credential_data)
                if not record:
                    logger.error("No active account found")
                    raise ValueError("No active account found")
                (user_id,email,country_cd,phone,first_name,
                 last_name,full_name,role_type,is_2fa_enabled,
                 is_email_verified,is_phone_verified,hashed_password,is_active) = record
            else:
                logger.error("Credential not in allowed format")
                raise ValueError("Unknown Credential Format")

            if not is_active:
                raise ValueError("Inactive User")
            token_id = str(uuid4())
            purpose = 'forgot_password'
            access_token = AccessTokenService.create_for_set_password(self._dbConn,token_id=token_id,purpose=purpose,user_id=user_id,email=email)
            if not access_token:
                raise ValueError
            self._backgroundTask.add_task(self._emailServices.send_reset_password_link,email=email,user_id=user_id,token = access_token)

        except ValueError as err:
            self._dbConn.rollback()
            logger.exception(err)
            return ForgotPasswordResponse()
        except Exception as err:
            self._dbConn.rollback()
            logger.exception("Unable to raise forget password")
            return ForgotPasswordResponse(
                msg="Internal Server Error",
                code=500,
                success=False,
                error=str(err)
            )
        else:
            self._dbConn.commit()
            return ForgotPasswordResponse()

    def reset_password(self, *, request: SetPasswordRequest, token_payload: dict):
        decode_data = token_payload
        try:
            if request and request.new_password == request.confirm_new_password:
                hashed_password = hashSecrets(request.new_password)
                record = UserRepository.reset_password(self._dbConn,user_id=decode_data['user_id'], email=decode_data['email'], hashed_password=hashed_password)
                if not record:
                    raise ValueError

                if not AccessTokenService.mark_token_as_used(self._dbConn,token_id=decode_data['token_id']):
                    raise ValueError

                self._backgroundTask.add_task(self._emailServices.reset_password_success,
                                              email=decode_data['email'],
                                              user_id = decode_data['user_id'],
                                              change_at = record[0]
                                              )

        except Exception as err:
            self._dbConn.rollback()
            logger.exception("Password Reset Failed")
            return  SetPasswordResponse(
                msg="Password Updated",
                code=status.HTTP_400_BAD_REQUEST,
                success=True,
                user_id=decode_data['user_id'],
                email=decode_data['email']
            )
        else:
            self._dbConn.commit()
            return SetPasswordResponse(
                msg="Password Updated",
                code=status.HTTP_200_OK,
                success=True,
                user_id=decode_data['user_id'],
                email=decode_data['email']
            )