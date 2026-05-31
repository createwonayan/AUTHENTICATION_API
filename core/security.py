from datetime import timedelta
from datetime import datetime,UTC
from jwt import encode,decode
from core.config import JWTConfig
from core.logger import logger
from jwt.exceptions import ExpiredSignatureError


def create_access_token(payload: dict, *,
                        secret_key:str =  JWTConfig.SECRET_KEY,
                        algorithm:str = JWTConfig.ALGORITHM,
                        access_token_expire_min:int = JWTConfig.ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    """
    Creates a JWT access token with the provided data and an expiration time.

    Args:
        data (dict): A dictionary containing the data to be included in the token payload.

    Returns:
        str: A JWT access token as a string.
        :param payload:
        :param access_token_expire_min:
        :param algorithm:
        :param secret_key:
    """
    try:
        to_encode = payload.copy()
        expire = datetime.now(UTC) + timedelta(minutes=access_token_expire_min)
        to_encode.update({"exp": expire})
        encoded_jwt = encode(to_encode, secret_key, algorithm=algorithm)
        logger.info(encoded_jwt)
        return encoded_jwt

    except Exception as error:
        logger.error(f"❌ Failed to create access token!\nCAUSE::{error}")
        raise


def create_refresh_token(data: dict) -> str:
    """
    Creates a JWT refresh token with the provided data and an expiration time.

    Args:
        data (dict): A dictionary containing the data to be included in the token payload.

    Returns:
        str: A JWT refresh token as a string.
    """
    try:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=JWTConfig.REFRESH_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = encode(to_encode, JWTConfig.SECRET_KEY, algorithm=JWTConfig.ALGORITHM)
        return encoded_jwt

    except Exception as error:
        logger.error(f"❌ Failed to create refresh token!\nCAUSE::{error}")
        raise

def verify_token(token: str) -> dict:
    """
    Verifies a JWT token and returns the decoded payload if the token is valid.

    Args:
        token (str): The JWT token to be verified.
    Returns:
        dict: The decoded payload of the token if it is valid.
    Raises:
        Exception: If the token is invalid or expired, an exception is raised.
    """
    try:
        decoded_token = decode(token, JWTConfig.SECRET_KEY, algorithms=[JWTConfig.ALGORITHM])
        return decoded_token
    except ExpiredSignatureError as error:
        logger.exception("Token expired")
        raise

    except Exception as error:
        logger.error(f"❌ Failed to verify token!\nCAUSE::{error}")
        raise
