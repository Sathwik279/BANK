from fastapi import FastAPI, Depends, HTTPException
from database_init import engine
from database_models import Base, Users, Accounts, Transactions
import datetime
from utility import get_db, validate_user, error_handler
from decimal import Decimal
from auth import get_password_hash, verify_password, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_user

# session  imports
from sqlalchemy.orm import Session

from pydantic_models import CreateUser, Transaction, UpdateUser, LoginUser, Token, DebitUpdate




app = FastAPI()

# creating the tables in the database
Base.metadata.create_all(engine)

# -- endpoints

# --- welcome
@app.get("/")
def greet():
    return "Welcome to our RARE Bank"

# --- users endpoints

# 1. signup a user
@app.post("/signup", response_model=Token)
@error_handler
def signup_user(user: CreateUser, db: Session = Depends(get_db)):
    # as the UserCreate is a pydantic class validation and json from data is automatically collected in that form
    # dont use database models to receive form json or body data
    existing_user = db.query(Users).filter(Users.phone == user.phone).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Phone number already registered")
        
    hashed_password = get_password_hash(user.password)
    new_user = Users(name=user.name,dob=user.dob, phone=user.phone, hashed_password=hashed_password)
    validate_user(new_user)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Generate token for the newly signed up user to automatically log them in
    access_token_expires = datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": new_user.phone}, expires_delta=access_token_expires)
    
    return {"access_token": access_token, "token_type": "bearer"}

# in this we wont use any form to pass the user_id in body so using path parameter
# 1. read a user
@app.get("/user/{user_id}")
@error_handler
def read_user(user_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this user's data")
        
    user_to_query = db.query(Users).filter(Users.user_id == user_id).first()
    if(user_to_query == None):
        raise HTTPException(status_code = 404, detail="User not found")
    return user_to_query

# 1. update a user
@app.put("/user/{user_id}")
@error_handler
def update_user(user_id: int, user: UpdateUser, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to modify this user's data")
    
    user_to_update = db.query(Users).filter(Users.user_id == user_id).first()
    if not user_to_update:
        raise HTTPException(status_code=404, detail="User not found")
        
    user_dict = user.model_dump()

    for key,value in user_dict.items():
        if(value != None and key=='password'):
            user_to_update.hashed_password = get_password_hash(value)
        elif(value != None):
            setattr(user_to_update, key, value)
    
    validate_user(user_to_update)
    db.commit()
    db.refresh(user_to_update)
    return {"message": "User updated successfully"}


# 1. delete a user
@app.delete("/user/{user_id}")
@error_handler
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this user")
        
    user = db.query(Users).filter(Users.user_id == user_id).first()
    # the delete method takes a user object to delete not an integer id
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"message": "User deleted successfully"}
    
    
# --- account endpoints

# 1. create an account
@app.post("/accounts/{user_id}")
@error_handler
def create_account(user_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to create an account for this user")
        
    user = db.query(Users).filter(Users.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    new_account = Accounts(user_id = user_id, balance = 0.00)
    db.add(new_account)
    db.commit()
    return {"message": "Account created successfully"}

# 2. read an account
@app.get("/account/{account_id}")
@error_handler
def read_account(account_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    user_account = db.query(Accounts).filter(Accounts.account_id == account_id).first()
    if not user_account:
        raise HTTPException(status_code=404, detail="Account not found")
    if user_account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this account")
        
    return user_account

# @app.put("/account/credit")
# @error_handler
# def update_account(account_id: int, credit: Numeric, db: Session = Depends(get_db)):
#     user_account = db.query(Accounts).filter(Accounts.account_id == account_id).first()
#     if not user_account:
#         raise HTTPException(status_code=404, detail="Account not found")
        
#     user_account.balance += credit
#     db.commit()
#     db.refresh(user_account)
#     return {"message": "Money credited successfully"}

# 2. update an account
@app.put("/account/{account_id}")
@error_handler
def update_account(account_id: int, debit_update: DebitUpdate, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if debit_update.debit <= 0:
        raise HTTPException(status_code=400, detail="Debit amount must be greater than zero")
        
    # .with_for_update() applies a row-level lock on this account until the transaction commits
    user_account = db.query(Accounts).filter(Accounts.account_id == account_id).with_for_update().first()
    if not user_account:
        raise HTTPException(status_code=404, detail="Account not found")
    if user_account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to modify this account")
        
    if(user_account.balance >= debit_update.debit):
        user_account.balance -= debit_update.debit
    else:
        raise HTTPException(status_code=400, detail="Balance is less than debit")
    db.commit()
    db.refresh(user_account)
    return {"message": "Money debited successfully"}

# 2. delete an account
@app.delete("/account/{account_id}")
@error_handler
def delete_account(account_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    user_account = db.query(Accounts).filter(Accounts.account_id == account_id).first()
    if not user_account:
        raise HTTPException(status_code=404, detail="Account not found")
    if user_account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this account")
        
    db.delete(user_account)
    db.commit()
    # db.refresh(user_account) this must not be used in delete as it tries to fetch the row after deleting
    return {"message": "Account deleted successfully"}

# transaction endpoints only one
@app.post("/transactions")
@error_handler
def create_transaction(transaction: Transaction, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if transaction.debit <= 0:
        raise HTTPException(status_code=400, detail="Transaction amount must be greater than zero")
    if transaction.from_account_id == transaction.to_account_id:
        raise HTTPException(status_code=400, detail="Cannot transfer to the same account")
        
    # To prevent deadlocks, we MUST lock the accounts in a consistent order (lowest ID first)
    if transaction.from_account_id < transaction.to_account_id:
        from_account = db.query(Accounts).filter(Accounts.account_id == transaction.from_account_id).with_for_update().first()
        to_account = db.query(Accounts).filter(Accounts.account_id == transaction.to_account_id).with_for_update().first()
    else:
        # Lock to_account first if its ID is lower
        to_account = db.query(Accounts).filter(Accounts.account_id == transaction.to_account_id).with_for_update().first()
        from_account = db.query(Accounts).filter(Accounts.account_id == transaction.from_account_id).with_for_update().first()

    if not from_account or not to_account:
        raise HTTPException(status_code=404, detail="Account not found")
    if from_account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to initiate a transaction from this account")
        
    if(from_account.balance >= transaction.debit):
        from_account.balance -= transaction.debit
        to_account.balance += transaction.debit
    else:
        raise HTTPException(status_code = 400, detail = "Balance is less than debit")
    transaction_entry = Transactions(from_account_id = transaction.from_account_id, to_account_id = transaction.to_account_id, amount = transaction.debit)
    db.add(transaction_entry)
    db.commit()
    db.refresh(from_account)
    db.refresh(to_account)
    return {"message": "Money debited successfully"}

@app.post("/login", response_model=Token)
@error_handler
def login(login_data: LoginUser, db: Session = Depends(get_db)):
    # 1. Find the user by phone
    user = db.query(Users).filter(Users.phone == login_data.phone).first()
    
    # 2. Verify user exists and password is correct
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect phone number or password", headers={"WWW-Authenticate": "Bearer"})
    
    # 3. Generate token
    access_token_expires = datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.phone}, expires_delta=access_token_expires)
    
    # 4. Return the token
    return {"access_token": access_token, "token_type": "bearer"}
