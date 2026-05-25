from pydantic import BaseModel
import datetime
from typing import Optional
from decimal import Decimal

class CreateUser(BaseModel):
    name: str
    dob: datetime.date
    phone: str
    password: str

class UpdateUser(CreateUser):
    name: Optional[str] = None
    dob: Optional[datetime.date] = None
    phone: Optional[str] = None
    password: Optional[str] = None

class Transaction(BaseModel):
    from_account_id: int
    to_account_id: int
    debit: Decimal

class DebitUpdate(BaseModel):
    debit: Decimal

class Token(BaseModel):
    access_token: str
    token_type: str

class LoginUser(BaseModel):
    phone: str
    password: str