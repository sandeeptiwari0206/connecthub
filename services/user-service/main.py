from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from pymongo import MongoClient
from bson import ObjectId
import jwt
import boto3
import os
from datetime import datetime
import uuid

app = FastAPI(title="ConnectHub User Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")
JWT_ALGORITHM = "HS256"
S3_BUCKET = os.getenv("S3_BUCKET", "connecthub-media")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

client = MongoClient(MONGO_URI)
db = client["connecthub"]
users_col = db["users"]
security = HTTPBearer()

s3_client = boto3.client("s3", region_name=AWS_REGION)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

def serialize_user(user: dict) -> dict:
    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)
    return user

class UpdateProfileRequest(BaseModel):
    name: str | None = None
    bio: str | None = None

# Routes
@app.get("/health")
def health():
    return {"status": "healthy", "service": "user-service"}

@app.get("/users/{user_id}")
def get_user(user_id: str):
    try:
        user = users_col.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return serialize_user(user)

@app.get("/users")
def search_users(q: str = "", limit: int = 20):
    query = {}
    if q:
        query = {"$or": [
            {"name": {"$regex": q, "$options": "i"}},
            {"email": {"$regex": q, "$options": "i"}}
        ]}
    users = list(users_col.find(query).limit(limit))
    return [serialize_user(u) for u in users]

@app.put("/users/me")
def update_profile(data: UpdateProfileRequest, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    update_fields = {k: v for k, v in data.dict().items() if v is not None}
    if not update_fields:
        raise HTTPException(status_code=400, detail="Nothing to update")
    users_col.update_one({"_id": ObjectId(user_id)}, {"$set": update_fields})
    return {"message": "Profile updated"}

@app.post("/users/me/avatar")
async def upload_avatar(file: UploadFile = File(...), current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    ext = file.filename.split(".")[-1]
    key = f"avatars/{user_id}/{uuid.uuid4()}.{ext}"
    content = await file.read()
    try:
        s3_client.put_object(Bucket=S3_BUCKET, Key=key, Body=content, ContentType=file.content_type)
        url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{key}"
        users_col.update_one({"_id": ObjectId(user_id)}, {"$set": {"profile_picture": url}})
        return {"profile_picture": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/users/{target_id}/follow")
def follow_user(target_id: str, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    if user_id == target_id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")
    target = users_col.find_one({"_id": ObjectId(target_id)})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    users_col.update_one({"_id": ObjectId(user_id)}, {"$addToSet": {"following": target_id}})
    users_col.update_one({"_id": ObjectId(target_id)}, {"$addToSet": {"followers": user_id}})
    return {"message": f"Now following {target['name']}"}

@app.post("/users/{target_id}/unfollow")
def unfollow_user(target_id: str, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    users_col.update_one({"_id": ObjectId(user_id)}, {"$pull": {"following": target_id}})
    users_col.update_one({"_id": ObjectId(target_id)}, {"$pull": {"followers": user_id}})
    return {"message": "Unfollowed successfully"}

@app.get("/users/{user_id}/followers")
def get_followers(user_id: str):
    user = users_col.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    followers = list(users_col.find({"_id": {"$in": [ObjectId(fid) for fid in user.get("followers", [])]}}))
    return [serialize_user(f) for f in followers]

@app.get("/users/{user_id}/following")
def get_following(user_id: str):
    user = users_col.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    following = list(users_col.find({"_id": {"$in": [ObjectId(fid) for fid in user.get("following", [])]}}))
    return [serialize_user(f) for f in following]

@app.get("/users/suggested/{user_id}")
def suggested_users(user_id: str):
    user = users_col.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    exclude = [ObjectId(user_id)] + [ObjectId(x) for x in user.get("following", [])]
    suggestions = list(users_col.find({"_id": {"$nin": exclude}}).limit(10))
    return [serialize_user(u) for u in suggestions]
