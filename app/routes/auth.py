from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import ACCESS_TOKEN_EXPIRE_MINUTES, create_access_token
from app.dependencies import get_current_user, require_roles
from app.schemas import LoginRequest, TokenResponse
from app.users import verify_user_credentials


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest):
    user = verify_user_credentials(
        user_id=request.user_id,
        password=request.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        user_id=user["user_id"],
        role=user["role"],
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me")
def get_logged_in_user(
    current_user: dict = Depends(get_current_user),
):
    return current_user


@router.get("/agent-dashboard")
def get_agent_dashboard(
    current_user: dict = Depends(require_roles("agent", "admin")),
):
    return {
        "message": "Agent dashboard access granted",
        "user_id": current_user["user_id"],
        "role": current_user["role"],
    }
