

from pydantic import BaseModel,Field
from typing import Optional, Any

class ResponseBase(BaseModel):
    msg:str
    success:bool
    code:int
    error:Optional[str|Any] = None
    data:Any = None

class ErrorResponseBase(ResponseBase):
    success:bool = Field(default=False, frozen=True)
    data:Any = Field(default=None, frozen=True)