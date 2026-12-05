from fastapi import APIRouter, status

from app.api.deps import CurrentUserDep, SettingsDep, UserRepoDep
from app.core.exceptions import AuthenticationError, ConflictError, ValidationError
from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register_user(
    payload: RegisterRequest,
    user_repo: UserRepoDep,
    settings: SettingsDep,
) -> TokenResponse:
    """Create a new user account and return a JWT access token."""
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
        raise ValidationError("Please enter a valid email address.")

    if user_repo.get_by_email(normalized_email) is not None:
        raise ConflictError("An account with this email already exists.")

    user = user_repo.create(
        email=normalized_email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )
    token = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            created_at=user.created_at,
        ),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in with email and password",
)
def login_user(
    payload: LoginRequest,
    user_repo: UserRepoDep,
    settings: SettingsDep,
) -> TokenResponse:
    """Authenticate credentials and return a JWT access token."""
    user = user_repo.get_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            created_at=user.created_at,
        ),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently signed-in user",
)
def get_me(current_user: CurrentUserDep) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        created_at=current_user.created_at,
    )
