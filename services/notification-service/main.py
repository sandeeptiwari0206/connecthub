from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from pymongo import MongoClient, DESCENDING
from bson import ObjectId
import jwt
import os
from datetime import datetime

app = FastAPI(title="ConnectHub Notification Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")

client = MongoClient(MONGO_URI)
db = client["connecthub"]
notifications_col = db["notifications"]

security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

class CreateNotificationRequest(BaseModel):
    recipient_id: str
    sender_id: str
    type: str  # like, comment, follow, mention
    post_id: str | None = None
    message: str

@app.get("/health")
def health():
    return {"status": "healthy", "service": "notification-service"}

@app.post("/notifications")
def create_notification(data: CreateNotificationRequest):
    """Internal endpoint to create notifications (called by other services)"""
    if data.recipient_id == data.sender_id:
        return {"message": "Skipped self-notification"}

    notif = {
        "recipient_id": data.recipient_id,
        "sender_id": data.sender_id,
        "type": data.type,
        "post_id": data.post_id,
        "message": data.message,
        "is_read": False,
        "created_at": datetime.utcnow()
    }
    result = notifications_col.insert_one(notif)
    notif["_id"] = str(result.inserted_id)
    return notif

@app.get("/notifications")
def get_notifications(
    skip: int = 0,
    limit: int = 30,
    current_user=Depends(get_current_user)
):
    user_id = current_user["sub"]
    notifications = list(
        notifications_col
        .find({"recipient_id": user_id})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    for n in notifications:
        n["_id"] = str(n["_id"])
    return notifications

@app.get("/notifications/unread-count")
def get_unread_count(current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    count = notifications_col.count_documents({"recipient_id": user_id, "is_read": False})
    return {"unread_count": count}

@app.post("/notifications/mark-read")
def mark_all_read(current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    notifications_col.update_many(
        {"recipient_id": user_id, "is_read": False},
        {"$set": {"is_read": True}}
    )
    return {"message": "All notifications marked as read"}

@app.post("/notifications/{notification_id}/read")
def mark_one_read(notification_id: str, current_user=Depends(get_current_user)):
    notifications_col.update_one(
        {"_id": ObjectId(notification_id)},
        {"$set": {"is_read": True}}
    )
    return {"message": "Notification marked as read"}
