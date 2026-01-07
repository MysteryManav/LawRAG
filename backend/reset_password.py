import sys
from sqlmodel import Session, select, create_engine
from app.core.security import get_password_hash
from app.models.user import User
from app.api.deps import get_db
from app.core.config import settings

# Setup
engine = create_engine(settings.DATABASE_URL)


def reset_password(email, new_password):
    print(f"Resetting password for {email}...")

    with Session(engine) as db:
        statement = select(User).where(User.email == email)
        user = db.exec(statement).first()

        if not user:
            print(f"User {email} not found! Creating new user...")
            hashed_pwd = get_password_hash(new_password)
            user = User(
                email=email,
                hashed_password=hashed_pwd,
                full_name="Admin User",
                role="admin",
            )
            db.add(user)
            db.commit()
            print(f"Created user {email} with password: {new_password}")
            return

        hashed_pwd = get_password_hash(new_password)
        user.hashed_password = hashed_pwd
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Password updated for {email}. New password: {new_password}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python reset_password.py <email> <new_password>")
        print("Example: python reset_password.py test@test.com password123")
    else:
        reset_password(sys.argv[1], sys.argv[2])
