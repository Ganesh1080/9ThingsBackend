from fastapi import APIRouter, Depends
from database import get_collection
from auth import get_current_user

router = APIRouter(tags=["Dashboard"])


@router.get("/api/dashboard/")
async def dashboard_stats(current_user=Depends(get_current_user)):
    nodes_col = get_collection("light_nodes")
    alerts_col = get_collection("alerts")
    metrics_col = get_collection("daily_metrics")
    schedules_col = get_collection("smart_schedules")

    # Light node counts
    lights = await nodes_col.find({"node_type": "Light"}).to_list(None)
    light_unknown = sum(1 for n in lights if n["status"] == "Unknown")
    light_fault = sum(1 for n in lights if n["status"] == "Fault")
    light_disc = sum(1 for n in lights if n["status"] == "Disconnected")
    total_lights = len(lights)

    ccms = await nodes_col.find({"node_type": "CCMS"}).to_list(None)
    total_ccms = len(ccms)

    # Alerts (latest 10)
    raw_alerts = await alerts_col.find().sort("created_at", -1).limit(10).to_list(10)
    alert_data = [
        {"id": str(a["_id"]), "message": a["message"], "time": a["time"]}
        for a in raw_alerts
    ]

    # Latest daily metric
    metric = await metrics_col.find().sort("date", -1).limit(1).to_list(1)
    metric = metric[0] if metric else None
    energy_data = {
        "percentage": metric["energy_saved_percentage"] if metric else 0,
        "change": metric["energy_change"] if metric else 0,
    }
    lifespan = metric["device_lifespan"] if metric else 0

    # Smart schedules
    raw_schedules = await schedules_col.find().sort("order", 1).to_list(None)
    schedule_data = [{"time": s["time_label"], "level": s["dimming_level"]} for s in raw_schedules]

    # Zone Statistics
    users_col = get_collection("users")
    all_users = await users_col.find({}).to_list(None)
    zones = ["North", "South", "East", "West", "Central", "North-East"]
    zone_stats = []
    for z in zones:
        count = sum(1 for u in all_users if u.get("zone") == z)
        zone_stats.append({"name": z, "value": count})

    return {
        "energySavings": energy_data,
        "smartSchedule": schedule_data,
        "lightStatus": {
            "unknown": light_unknown,
            "fault": light_fault,
            "disconnected": light_disc,
        },
        "alerts": alert_data,
        "deviceLifespan": lifespan,
        "inventory": {"light": total_lights, "ccms": total_ccms},
        "zoneStats": zone_stats,
    }

