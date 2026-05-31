from CRUD.token import add_to_token_log, check_valid_token, mark_as_used
from core.database import DBConn
from uuid import  uuid4
from random import randint
from core.logger import  logger

class TokenRepository:

    @staticmethod
    def add_to_token_log(dbConn:DBConn,*, token_id:str,user_id:str,email:str,token:str,purpose:str)-> None | int:
        variables = (token_id,user_id,email,token,purpose)
        query = add_to_token_log
        logger.info(f"VARIABLES::{variables}")
        total_rows_affected = dbConn.execute_command(query=query,variables=variables)
        return total_rows_affected

    @staticmethod
    def check_valid_token(dbConn:DBConn,*, token_id, purpose):
        variables = (token_id,purpose,)
        query = check_valid_token
        logger.info(f"VARIABLES::{variables}")
        record = dbConn.execute_query(query=query,variables=variables, fetchone=True)
        return record

    @staticmethod
    def update_token_log(dbConn:DBConn,*,token_id:str):
        variables = (token_id,)
        query = mark_as_used
        logger.info(f"VARIABLES::{variables}")
        total_rows_affected = dbConn.execute_command(query=query,variables=variables)
        return total_rows_affected