import sys
import os
from sqlmodel import Session, select, create_engine
from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.api.deps import get_db

# Setup
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)


def debug_auth():
    email = "test_debug@test.com"
    password = "password123"

    print(f"Testing Auth for {email}")

    # 1. Test Hash/Verify
    hashed = get_password_hash(password)
    print(f"Hash generated: {hashed[:10]}...")
    is_valid = verify_password(password, hashed)
    print(f"Verification (direct): {is_valid}")

    if not is_valid:
        print("CRITICAL: Password verification failed immediately!")
        return

    # 2. Test DB access
    with Session(engine) as db:
        # Cleanup
        existing = db.exec(select(User).where(User.email == email)).first()
        if existing:
            db.delete(existing)
            db.commit()
            print("Cleaned up existing user")

        # Create
        user = User(email=email, hashed_password=hashed)
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"User created with ID: {user.id}")

        # Verify from DB
        stored_user = db.get(User, user.id)
        is_valid_db = verify_password(password, stored_user.hashed_password)
        print(f"Verification (from DB): {is_valid_db}")

        if not is_valid_db:
            print("CRITICAL: Password verification failed after DB fetch!")


if __name__ == "__main__":
    debug_auth()
