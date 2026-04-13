from fastapi import APIRouter, Depends
from database import get_collection
from auth import get_current_user

router = APIRouter(tags=["Residents"])

TARIFF = 8.50


@router.get("/api/residents/stats/")
async def resident_stats(current_user=Depends(get_current_user)):
    users_col = get_collection("users")
    readings_col = get_collection("energy_readings")

    users = await users_col.find().to_list(None)
    data = []

    for u in users:
        uid = str(u["_id"])
        docs = await readings_col.find({"user_id": uid}).to_list(None)

        total_kw = sum(d.get("total_kw", 0) for d in docs)
        avg_pf = (
            sum(d.get("power_factor", 0.98) for d in docs) / len(docs)
            if docs
            else 0.98
        )
        units = round(total_kw, 2)

        data.append({
            "id": uid,
            "username": u["username"],
            "email": u["email"],
            "phone_number": u.get("phone_number", ""),
            "location": u.get("location", ""),
            "system_id": u.get("system_id", f"ID-{uid[:6]}"),
            "units": units,
            "cost": round(units * TARIFF, 2),
            "pf": round(avg_pf, 3),
            "status": "Active" if units > 0 else "Inactive",
        })

    return data
