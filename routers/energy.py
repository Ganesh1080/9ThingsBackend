import builtins
import random
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, Query

from auth import get_current_user
from database import get_collection

router = APIRouter(tags=["Energy"])

TARIFF = 8.50


def _utcnow():
    return datetime.now(timezone.utc)


# ─── ENERGY STATS ────────────────────────────────────────────────────────────

@router.get("/api/energy/stats/")
async def energy_stats(
    range: str = Query("day"),
    user_id: str = Query(None),
    current_user=Depends(get_current_user),
):
    readings_col = get_collection("energy_readings")
    now = _utcnow()
    data_points = []
    time_range = range  # alias — 'range' param shadows Python's built-in

    # Determine target user filter
    target_user_id = None
    if user_id and (current_user.get("is_staff") or current_user.get("is_superuser")):
        target_user_id = user_id
    elif not (current_user.get("is_staff") or current_user.get("is_superuser")):
        target_user_id = str(current_user["_id"])

    if time_range == "day":
        for i in builtins.range(24):
            t = now - timedelta(hours=(23 - i))
            time_str = t.strftime("%H:00")
            query = {}
            if target_user_id:
                query["user_id"] = target_user_id
            reading = await readings_col.find_one({
                **query,
                "timestamp": {
                    "$gte": t.replace(minute=0, second=0, microsecond=0),
                    "$lt": t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1),
                }
            })
            data_points.append({
                "time": time_str,
                "R": round(reading["r_phase"], 2) if reading else round(random.uniform(2.0, 5.0), 2),
                "Y": round(reading["y_phase"], 2) if reading else round(random.uniform(2.0, 5.0), 2),
                "B": round(reading["b_phase"], 2) if reading else round(random.uniform(2.0, 5.0), 2),
            })

    elif time_range == "week":
        for i in builtins.range(7):
            date = now - timedelta(days=(6 - i))
            data_points.append({
                "time": date.strftime("%a"),
                "R": round(random.uniform(40, 60), 1),
                "Y": round(random.uniform(40, 60), 1),
                "B": round(random.uniform(40, 60), 1),
            })

    elif time_range == "month":
        for i in builtins.range(4):
            data_points.append({
                "time": f"Week {i + 1}",
                "R": round(random.uniform(200, 300), 0),
                "Y": round(random.uniform(200, 300), 0),
                "B": round(random.uniform(200, 300), 0),
            })

    elif time_range == "year":
        months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        for i, m in enumerate(months):
            data_points.append({
                "time": m,
                "R": round(random.uniform(1000, 1500), 0),
                "Y": round(random.uniform(1000, 1500), 0),
                "B": round(random.uniform(1000, 1500), 0),
            })

    return data_points


# ─── ENERGY MANAGEMENT ───────────────────────────────────────────────────────

@router.get("/api/energy/management/")
async def energy_management(
    user_id: str = Query(None),
    current_user=Depends(get_current_user),
):
    readings_col = get_collection("energy_readings")
    users_col = get_collection("users")
    now = _utcnow()

    # Determine target user
    target_user = None
    if user_id:
        target_user = await users_col.find_one({"_id": ObjectId(user_id)})

    async def aggregate_period(days=None, start_of_year=False):
        if start_of_year:
            start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            start = now - timedelta(days=days)

        query = {"timestamp": {"$gte": start}}
        if target_user:
            query["user_id"] = str(target_user["_id"])

        docs = await readings_col.find(query).to_list(None)
        if not docs:
            return {"units": 0, "cost": 0, "vln": 230.0, "vll": 400.0, "pf": 0.99, "ret_temp": 24.0, "duct_temp": 12.0}

        total_kw = sum(d.get("total_kw", 0) for d in docs)
        avg_vln = sum(d.get("vln", 230) for d in docs) / len(docs)
        avg_vll = sum(d.get("vll", 400) for d in docs) / len(docs)
        avg_pf = sum(d.get("power_factor", 0.99) for d in docs) / len(docs)
        avg_ret = sum(d.get("return_air_temp", 24) for d in docs) / len(docs)
        avg_duct = sum(d.get("duct_temp", 12) for d in docs) / len(docs)

        return {
            "units": round(total_kw, 2),
            "cost": round(total_kw * TARIFF, 2),
            "vln": round(avg_vln, 2),
            "vll": round(avg_vll, 2),
            "pf": round(avg_pf, 3),
            "ret_temp": round(avg_ret, 2),
            "duct_temp": round(avg_duct, 2),
        }

    period_data = {
        "today": await aggregate_period(days=1),
        "week": await aggregate_period(days=7),
        "month": await aggregate_period(days=30),
        "year": await aggregate_period(start_of_year=True),
    }

    # Trend data (last 24h global readings)
    trend_start = now - timedelta(hours=24)
    trend_docs = await readings_col.find(
        {"timestamp": {"$gte": trend_start}, "user_id": None}
    ).sort("timestamp", 1).to_list(None)

    def _trend(field):
        return [{"time": r["timestamp"].strftime("%H:%M"), "value": r[field]} for r in trend_docs]

    vln_trend = _trend("vln")
    vll_trend = _trend("vll")
    kw_trend = [{"time": r["timestamp"].strftime("%H:%M"), "value": r["total_kw"]} for r in trend_docs]
    ret_temp_trend = _trend("return_air_temp")
    duct_temp_trend = _trend("duct_temp")

    # Daily chart (last 7 days)
    daily_chart = []
    for i in builtins.range(7):
        date = now - timedelta(days=(6 - i))
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        day_docs = await readings_col.find(
            {"timestamp": {"$gte": day_start, "$lt": day_end}, "user_id": None}
        ).to_list(None)
        day_units = sum(d.get("total_kw", 0) for d in day_docs)
        daily_chart.append({
            "date": date.strftime("%a"),
            "units": round(day_units, 2),
            "cost": round(day_units * TARIFF, 2),
        })

    # User meta
    user_meta = None
    if target_user:
        user_meta = {
            "username": target_user["username"],
            "email": target_user["email"],
            "phone": target_user.get("phone_number", "N/A"),
            "location": target_user.get("location", "N/A"),
            "system_id": target_user.get("system_id", "N/A"),
        }

    today = period_data["today"]
    return {
        "periods": period_data,
        "vln_trend": vln_trend,
        "vll_trend": vll_trend,
        "kw_trend": kw_trend,
        "ret_temp_trend": ret_temp_trend,
        "duct_temp_trend": duct_temp_trend,
        "daily_chart": daily_chart,
        "user_meta": user_meta,
        "current": {
            "vln": today["vln"],
            "vll": today["vll"],
            "pf": today["pf"],
            "ret_temp": today["ret_temp"],
            "duct_temp": today["duct_temp"],
            "kw": today["units"] / 24 if today["units"] else 0,
        },
    }


# ─── ENERGY HISTORY ──────────────────────────────────────────────────────────

@router.get("/api/energy/history/")
async def energy_history(current_user=Depends(get_current_user)):
    readings_col = get_collection("energy_readings")
    docs = await readings_col.find({"user_id": None}).sort("timestamp", -1).limit(100).to_list(100)

    data = []
    for r in docs:
        pf = r.get("power_factor", 1.0)
        total_kw = r.get("total_kw", 0)

        status = "Optimal Sync"
        status_color = "var(--accent-green)"
        if pf < 0.96:
            status = "Efficiency Alert"
            status_color = "var(--accent-yellow)"
        elif total_kw > 45:
            status = "Peak Load"
            status_color = "#ef4444"

        data.append({
            "id": str(r["_id"]),
            "time": r["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
            "total_kw": round(total_kw, 3),
            "vln": round(r.get("vln", 230), 2),
            "vll": round(r.get("vll", 400), 2),
            "pf": round(pf, 3),
            "ret_temp": round(r.get("return_air_temp", 24), 1),
            "duct_temp": round(r.get("duct_temp", 12), 1),
            "status": status,
            "status_color": status_color,
        })

    return data
