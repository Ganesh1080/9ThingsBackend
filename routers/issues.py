from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from auth import get_current_user, get_current_admin
from database import get_collection
from models import IssueReportIn, IssueStatusUpdate

router = APIRouter(tags=["Issues"])


def _serialize_issue(doc: dict, user: dict = None) -> dict:
    out = {
        "id": str(doc["_id"]),
        "node_id": doc.get("node_id", ""),
        "description": doc.get("description", ""),
        "status": doc.get("status", "Pending"),
        "created_at": doc["created_at"].strftime("%Y-%m-%dT%H:%M:%S") if isinstance(doc.get("created_at"), datetime) else str(doc.get("created_at", "")),
    }
    if user:
        out.update({
            "reported_by_username": user.get("username", ""),
            "reported_by_email": user.get("email", ""),
            "reported_by_phone": user.get("phone_number", "-"),
            "reported_by_location": user.get("location", "-"),
        })
    return out


# ─── CREATE ISSUE ─────────────────────────────────────────────────────────────

@router.post("/api/issues/", status_code=status.HTTP_201_CREATED)
async def create_issue(body: IssueReportIn, current_user=Depends(get_current_user)):
    issues_col = get_collection("issue_reports")
    doc = {
        "reported_by": str(current_user["_id"]),
        "node_id": body.node_id or "",
        "description": body.description,
        "status": "Pending",
        "created_at": datetime.now(timezone.utc),
    }
    result = await issues_col.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_issue(doc)


# ─── MY ISSUES ───────────────────────────────────────────────────────────────

@router.get("/api/issues/me/")
async def my_issues(current_user=Depends(get_current_user)):
    issues_col = get_collection("issue_reports")
    docs = await issues_col.find(
        {"reported_by": str(current_user["_id"])}
    ).sort("created_at", -1).to_list(None)
    return [_serialize_issue(d) for d in docs]


# ─── ADMIN LIST ──────────────────────────────────────────────────────────────

@router.get("/api/issues/admin/")
async def admin_issues(current_user=Depends(get_current_admin)):
    issues_col = get_collection("issue_reports")
    users_col = get_collection("users")
    docs = await issues_col.find().sort("created_at", -1).to_list(None)

    result = []
    for d in docs:
        reporter = await users_col.find_one({"_id": ObjectId(d["reported_by"])}) if d.get("reported_by") else None
        result.append(_serialize_issue(d, reporter))
    return result


# ─── MANAGE SINGLE ISSUE ─────────────────────────────────────────────────────

@router.get("/api/issues/{issue_id}/")
async def get_issue(issue_id: str, current_user=Depends(get_current_user)):
    issues_col = get_collection("issue_reports")
    doc = await issues_col.find_one({"_id": ObjectId(issue_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return _serialize_issue(doc)


@router.patch("/api/issues/{issue_id}/")
async def update_issue(issue_id: str, body: IssueStatusUpdate, current_user=Depends(get_current_user)):
    issues_col = get_collection("issue_reports")
    doc = await issues_col.find_one({"_id": ObjectId(issue_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Issue not found.")

    is_admin = current_user.get("is_staff") or current_user.get("is_superuser")
    is_owner = doc.get("reported_by") == str(current_user["_id"])

    if not (is_admin or is_owner):
        raise HTTPException(status_code=403, detail="You do not have permission to modify this issue.")

    await issues_col.update_one({"_id": ObjectId(issue_id)}, {"$set": {"status": body.status}})
    updated = await issues_col.find_one({"_id": ObjectId(issue_id)})
    return _serialize_issue(updated)


@router.delete("/api/issues/{issue_id}/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_issue(issue_id: str, current_user=Depends(get_current_admin)):
    issues_col = get_collection("issue_reports")
    result = await issues_col.delete_one({"_id": ObjectId(issue_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Issue not found.")
