from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import UserCreate, UserResponse, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise HTTPException(status_code=409, detail="Email already registered")

    new_user = User(
        full_name=user_data.full_name,
        email=str(user_data.email),
        hashed_password=hash_password(user_data.password),
        role="admin" if settings.ADMIN_EMAIL and str(user_data.email).lower() == settings.ADMIN_EMAIL.lower() else "operator",
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post("/login", response_model=TokenResponse)
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(User.email == login_data.email)
    )

    if not user or not verify_password(
        login_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    if settings.ADMIN_EMAIL and user.email.lower() == settings.ADMIN_EMAIL.lower() and user.role != "admin":
        user.role = "admin"
        db.commit()
        db.refresh(user)


    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user

from app.core.dependencies import require_role


@router.get("/admin-only")
def admin_only(current_user: User = Depends(require_role("admin"))):
    return {
        "message": "Welcome Admin! You have access to this resource.",
        "user": current_user.email,
        "role": current_user.role,
    }

@router.get("/operator-access")
def operator_access(
    current_user: User = Depends(require_role("admin", "operator"))
):
    return {
        "message": "Operator access granted",
        "user": current_user.email,
        "role": current_user.role,
    }


@router.get("/viewer-access")
def viewer_access(
    current_user: User = Depends(require_role("admin", "operator", "viewer"))
):
    return {
        "message": "Read-only access granted",
        "user": current_user.email,
        "role": current_user.role,
    }
from fastapi.security import OAuth2PasswordRequestForm


@router.post("/token", response_model=TokenResponse)
def oauth2_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == form_data.username)
    )

    if not user or not verify_password(
        form_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    if settings.ADMIN_EMAIL and user.email.lower() == settings.ADMIN_EMAIL.lower() and user.role != "admin":
        user.role = "admin"
        db.commit()
        db.refresh(user)


    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }




