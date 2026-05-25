from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, String, Integer, ForeignKey, Enum, Date, Numeric
import enum
Base = declarative_base() # this instance holds all the details of classes defined below

# sqlalchemy will by default take autoincrement if it is integer and primary key

# class TransactionType(enum.Enum):
#     credit = 'credit'
#     debit = 'debit'

class Users(Base):
    __tablename__ = 'users'

    user_id = Column(Integer, primary_key = True)
    name = Column(String(255))
    dob = Column(Date)
    phone = Column(String(50), unique=True)
    hashed_password = Column(String(255))

class Accounts(Base):
    __tablename__ = 'accounts'

    account_id = Column(Integer, primary_key = True)
    user_id = Column(Integer, ForeignKey('users.user_id'))
    balance = Column(Numeric(15,2))

class Transactions(Base):
    __tablename__ = 'transactions'

    transaction_id = Column(Integer, primary_key = True)
    from_account_id  = Column(Integer, ForeignKey('accounts.account_id'))
    to_account_id = Column(Integer, ForeignKey('accounts.account_id'))
    # transaction_type = Column(Enum(TransactionType), nullable = True)
    amount = Column(Numeric(15,2), nullable = True)