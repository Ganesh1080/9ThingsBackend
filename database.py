import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "9things_db")

client: AsyncIOMotorClient = None
db = None


async def connect_db():
    global client, db
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[MONGO_DB_NAME]
    # Create indexes
    await db.users.create_index("username", unique=True)
    await db.users.create_index("email", unique=True)
    await db.light_nodes.create_index("node_id", unique=True)
    await db.energy_readings.create_index("timestamp")
    print(f"[OK] Connected to MongoDB: {MONGO_DB_NAME}")


async def close_db():
    global client
    if client:
        client.close()
        print("[INFO] MongoDB connection closed.")


def get_collection(name: str):
    return db[name]
