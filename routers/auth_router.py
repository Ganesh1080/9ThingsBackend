from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from database import get_collection
from auth import (
    verify_password,
    create_access_token,
    create_refresh_token,
    SECRET_KEY,
    ALGORITHM,
)
from models import TokenResponse, RefreshRequest, TokenAccessResponse
from jose import JWTError, jwt

router = APIRouter(tags=["Auth"])


# Accept JSON body so the React frontend's axios.post({username, password}) works
class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/api/token/", response_model=TokenResponse)
async def login(body: LoginRequest):
    """
    Identical to DRF simplejwt TokenObtainPairView.
    Accepts JSON {username, password}, returns access + refresh JWT pair.
    """
    users_col = get_collection("users")
    user = await users_col.find_one({"username": body.username})

    if not user or not verify_password(body.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No active account found with the given credentials",
        )

    access_token = create_access_token(data={"sub": user["username"]})
    refresh_token = create_refresh_token(data={"sub": user["username"]})

    # Record login time
    from datetime import datetime
    await users_col.update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.utcnow()}}
    )

    return TokenResponse(access=access_token, refresh=refresh_token)


@router.post("/api/token/refresh/", response_model=TokenAccessResponse)
async def refresh_token(body: RefreshRequest):
    """
    Accepts a refresh token, returns a new access token.
    Mirrors DRF simplejwt TokenRefreshView.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token is invalid or expired",
    )
    try:
        payload = jwt.decode(body.refresh, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        token_type: str = payload.get("token_type")
        if username is None or token_type != "refresh":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    users_col = get_collection("users")
    user = await users_col.find_one({"username": username})
    if not user:
        raise credentials_exception

    access_token = create_access_token(data={"sub": username})
    return TokenAccessResponse(access=access_token)
