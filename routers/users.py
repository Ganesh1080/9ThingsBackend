import random
import string
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId

from database import get_collection
from auth import hash_password, get_current_user
from models import RegisterRequest, UserOut, ProfileOut, ProfileUpdateRequest

router = APIRouter(tags=["Users"])


def _generate_system_id() -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"ST-9-{suffix}"


def _serialize_user(user: dict) -> UserOut:
    last_login_str = user.get("last_login")
    if isinstance(last_login_str, datetime):
        last_login_str = last_login_str.strftime("%Y-%m-%dT%H:%M:%S")
    else:
        last_login_str = str(last_login_str) if last_login_str else None

    profile = ProfileOut(
        phone_number=user.get("phone_number", ""),
        location=user.get("location", ""),
        system_id=user.get("system_id", ""),
        last_login=last_login_str
    )
    return UserOut(
        id=str(user["_id"]),
        username=user["username"],
        email=user["email"],
        profile=profile,
        is_staff=user.get("is_staff", False),
        is_superuser=user.get("is_superuser", False),
        last_login=last_login_str
    )


# ─── REGISTER ────────────────────────────────────────────────────────────────

@router.post("/api/register/", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest):
    users_col = get_collection("users")

    if await users_col.find_one({"username": body.username}):
        raise HTTPException(status_code=400, detail="Username already exists.")
    if await users_col.find_one({"email": body.email}):
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user_doc = {
        "username": body.username,
        "email": body.email,
        "hashed_password": hash_password(body.password),
        "phone_number": body.phone_number or "",
        "location": body.location or "",
        "system_id": _generate_system_id(),
        "is_staff": False,
        "is_superuser": False,
    }
    result = await users_col.insert_one(user_doc)
    return {"id": str(result.inserted_id), "username": body.username, "email": body.email}


# ─── PROFILE ─────────────────────────────────────────────────────────────────

@router.get("/api/user/profile/", response_model=UserOut)
async def get_profile(current_user=Depends(get_current_user)):
    return _serialize_user(current_user)


@router.patch("/api/user/profile/update/")
async def update_profile(body: ProfileUpdateRequest, current_user=Depends(get_current_user)):
    users_col = get_collection("users")
    update_fields = {}
    if body.username is not None and body.username != current_user["username"]:
        if await users_col.find_one({"username": body.username}):
            raise HTTPException(status_code=400, detail="Username already exists.")
        update_fields["username"] = body.username
    if body.phone_number is not None:
        update_fields["phone_number"] = body.phone_number
    if body.location is not None:
        update_fields["location"] = body.location

    if update_fields:
        await users_col.update_one(
            {"_id": current_user["_id"]},
            {"$set": update_fields}
        )

    updated = await users_col.find_one({"_id": current_user["_id"]})
    return _serialize_user(updated)


# ─── FORGOT PASSWORD ─────────────────────────────────────────────────────────

@router.post("/api/user/forgot-password/")
async def forgot_password(body: dict):
    email = body.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")

    users_col = get_collection("users")
    user = await users_col.find_one({"email": email})

    if user:
        reset_token = "".join(random.choices(string.ascii_letters + string.digits, k=20))
        print("--- RESET EMAIL SIMULATION ---")
        print(f"To: {email}")
        print(f"Link: http://localhost:5173/reset-password?token={reset_token}")
        print("------------------------------")
        return {"message": "Password reset link sent to your email (check console)."}

    raise HTTPException(status_code=404, detail="No user found with this email.")
