"""
seed.py — Populates MongoDB with sample data matching the old SQLite seed scripts.
Run with: python seed.py
Make sure MongoDB is running and your venv is active.
"""
import asyncio
import os
import random
import string
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import bcrypt

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "9things_db")
def hash_pw(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def gen_system_id():
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"ST-9-{suffix}"


async def seed():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[MONGO_DB_NAME]

    print("Seeding MongoDB...")

    # -- Users --
    await db.users.delete_many({})
    
    # Zone mapping helper
    zonal_distribution = [
        {"location": "Delhi, DL", "zone": "North"},
        {"location": "Bangalore, KA", "zone": "South"},
        {"location": "Kolkata, WB", "zone": "East"},
        {"location": "Mumbai, MH", "zone": "West"},
        {"location": "Bhopal, MP", "zone": "Central"},
        {"location": "Guwahati, AS", "zone": "North-East"},
    ]

    users = [
        {
            "username": "admin",
            "email": "admin@9things.com",
            "hashed_password": hash_pw("admin123"),
            "phone_number": "+91-9876543210",
            "location": "Mumbai, MH",
            "zone": "West",
            "system_id": gen_system_id(),
            "is_staff": True,
            "is_superuser": True,
        },
        {
            "username": "resident1",
            "email": "resident1@9things.com",
            "hashed_password": hash_pw("resident123"),
            "phone_number": "+91-9123456780",
            "location": "Bangalore, KA",
            "zone": "South",
            "system_id": gen_system_id(),
            "is_staff": False,
            "is_superuser": False,
        },
        {
            "username": "resident2",
            "email": "resident2@9things.com",
            "hashed_password": hash_pw("resident123"),
            "phone_number": "+91-9234567891",
            "location": "Delhi, DL",
            "zone": "North",
            "system_id": gen_system_id(),
            "is_staff": False,
            "is_superuser": False,
        },
    ]

    # Add 12 more random users distributed across zones
    for i in range(3, 15):
        dist = zonal_distribution[i % len(zonal_distribution)]
        users.append({
            "username": f"resident{i}",
            "email": f"resident{i}@9things.com",
            "hashed_password": hash_pw("resident123"),
            "phone_number": f"+91-90000{i:05d}",
            "location": dist["location"],
            "zone": dist["zone"],
            "system_id": gen_system_id(),
            "is_staff": False,
            "is_superuser": False,
        })

    result = await db.users.insert_many(users)
    user_ids = result.inserted_ids
    print(f"  [OK] {len(users)} users inserted.")

    # -- Light Nodes --
    await db.light_nodes.delete_many({})
    statuses = ["On", "Off", "Fault", "Disconnected", "Unknown"]
    light_nodes = []
    for i in range(1, 21):
        light_nodes.append({
            "node_id": f"LN-{i:03d}",
            "node_type": "Light",
            "status": random.choice(statuses),
        })
    for i in range(1, 6):
        light_nodes.append({
            "node_id": f"CCMS-{i:03d}",
            "node_type": "CCMS",
            "status": random.choice(["On", "Disconnected"]),
        })
    await db.light_nodes.insert_many(light_nodes)
    print(f"  [OK] {len(light_nodes)} light nodes inserted.")

    # -- Alerts --
    await db.alerts.delete_many({})
    alert_messages = [
        "High voltage surge detected on Phase R",
        "Node LN-007 disconnected unexpectedly",
        "Power factor dropped below threshold",
        "CCMS-002 went offline",
        "Scheduled maintenance due tomorrow",
        "Node LN-012 restored to normal",
        "Energy consumption peak alert",
        "System health check completed",
        "Node LN-003 fault detected",
        "Backup power system activated",
    ]
    now = datetime.now(timezone.utc)
    alerts = []
    for i, msg in enumerate(alert_messages):
        t = now - timedelta(hours=i * 2)
        alerts.append({
            "message": msg,
            "time": t.strftime("%I:%M %p"),
            "created_at": t,
        })
    await db.alerts.insert_many(alerts)
    print(f"  [OK] {len(alerts)} alerts inserted.")

    # -- Daily Metrics --
    await db.daily_metrics.delete_many({})
    metrics = []
    for i in range(7):
        metrics.append({
            "date": (now - timedelta(days=i)).strftime("%Y-%m-%d"),
            "energy_saved_percentage": round(random.uniform(18, 35), 1),
            "energy_change": round(random.uniform(-5, 5), 1),
            "device_lifespan": random.randint(1200, 1800),
        })
    await db.daily_metrics.insert_many(metrics)
    print(f"  [OK] {len(metrics)} daily metrics inserted.")

    # -- Smart Schedules --
    await db.smart_schedules.delete_many({})
    schedules = [
        {"time_label": "18:00", "dimming_level": 100, "order": 0},
        {"time_label": "20:00", "dimming_level": 80, "order": 1},
        {"time_label": "22:00", "dimming_level": 60, "order": 2},
        {"time_label": "00:00", "dimming_level": 40, "order": 3},
        {"time_label": "04:00", "dimming_level": 20, "order": 4},
        {"time_label": "06:00", "dimming_level": 0, "order": 5},
    ]
    await db.smart_schedules.insert_many(schedules)
    print(f"  [OK] {len(schedules)} smart schedules inserted.")

    # -- Energy Readings (global + per-user) --
    await db.energy_readings.delete_many({})
    readings = []
    # Global readings (no user)
    for i in range(100):
        t = now - timedelta(hours=i)
        r = round(random.uniform(10, 18), 2)
        y = round(random.uniform(10, 18), 2)
        b = round(random.uniform(10, 18), 2)
        readings.append({
            "user_id": None,
            "timestamp": t,
            "r_phase": r,
            "y_phase": y,
            "b_phase": b,
            "total_kw": round(r + y + b, 2),
            "vln": round(random.uniform(225, 235), 2),
            "vll": round(random.uniform(395, 405), 2),
            "power_factor": round(random.uniform(0.93, 1.0), 3),
            "return_air_temp": round(random.uniform(22, 28), 1),
            "duct_temp": round(random.uniform(10, 15), 1),
        })
    # Per-user readings
    for uid in user_ids:
        for i in range(30):
            t = now - timedelta(hours=i * 8)
            r = round(random.uniform(1, 4), 2)
            y = round(random.uniform(1, 4), 2)
            b = round(random.uniform(1, 4), 2)
            readings.append({
                "user_id": str(uid),
                "timestamp": t,
                "r_phase": r,
                "y_phase": y,
                "b_phase": b,
                "total_kw": round(r + y + b, 2),
                "vln": round(random.uniform(225, 235), 2),
                "vll": round(random.uniform(395, 405), 2),
                "power_factor": round(random.uniform(0.93, 1.0), 3),
                "return_air_temp": round(random.uniform(22, 28), 1),
                "duct_temp": round(random.uniform(10, 15), 1),
            })
    await db.energy_readings.insert_many(readings)
    print(f"  [OK] {len(readings)} energy readings inserted.")

    # -- Issue Reports --
    await db.issue_reports.delete_many({})
    issue_statuses = ["Pending", "In Progress", "Resolved"]
    issues_data = []
    for i, uid in enumerate(user_ids[1:], 1):  # skip admin
        issues_data.append({
            "reported_by": str(uid),
            "node_id": f"LN-{random.randint(1, 20):03d}",
            "description": f"Resident {i}: Flickering light near corridor on floor {i}.",
            "status": random.choice(issue_statuses),
            "created_at": now - timedelta(days=random.randint(0, 10)),
        })
    await db.issue_reports.insert_many(issues_data)
    print(f"  [OK] {len(issues_data)} issue reports inserted.")

    client.close()
    print("\nSeeding complete! Credentials:")
    print("  Admin  -> username: admin     | password: admin123")
    print("  User 1 -> username: resident1 | password: resident123")
    print("  User 2 -> username: resident2 | password: resident123")


if __name__ == "__main__":
    asyncio.run(seed())
