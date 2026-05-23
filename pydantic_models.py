from pydantic import BaseModel
import datetime
from decimal import Decimal

class User(BaseModel):
    name: str
    dob: datetime.date
    phone: str

class Transaction(BaseModel):
    from_account_id: int
    to_account_id: int
    debit: Decimal
