from sqlalchemy.orm import sessionmaker
import datetime
from database_models import Users
from fastapi import HTTPException
import functools
from database_init import engine

# this SessionLocal object is of type Session and gets the Connection with the database
SessionLocal = sessionmaker(autocommit = False, autoflush = False, bind = engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# validation functions
def validate_name(name: str):
    if(name == None or name == ''):
        return False
    return True

def validate_date(dob: datetime.date) -> bool:
    # Returns False if the date is in the future
    if dob >= datetime.date.today() or dob is None:
        return False
    return True

def validate_phone(ph: str):
    # Checks if phone string consists only of numbers and is at least 10 characters long
    if ph is None or not ph.isdigit() or len(ph) < 10:
        return False
    return True

def validate_user(user: Users):
    errors = []
    if(not validate_name(user.name)):
        errors.append("Enter valid username")
    if(not validate_date(user.dob)):
        errors.append("Enter valid dob")
    if(not validate_phone(user.phone)):
        errors.append("Enter valid phone number")
    
    if errors:
        raise HTTPException(status_code=400, detail=", ".join(errors))
    return "Success"

def error_handler(fun):
    @functools.wraps(fun)
    def wrapper(*args, **kwargs):
        try:
            return fun(*args, **kwargs)
        except HTTPException as http_exc:
            # Re-raise known FastAPI HTTPExceptions (e.g., from validation)
            raise http_exc
        except Exception as e:
            # Log the unexpected error and return a 500 code with the error message
            print(f"Unexpected exception in {fun.__name__}: {e}")
            raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    return wrapper
