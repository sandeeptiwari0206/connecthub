from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pymongo import MongoClient, DESCENDING
from bson import ObjectId
import jwt
import os
import httpx
from datetime import datetime

app = FastAPI(title="ConnectHub Feed Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")
POST_SERVICE_URL = os.getenv("POST_SERVICE_URL", "http://post-service:8003")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8002")

client = MongoClient(MONGO_URI)
db = client["connecthub"]
users_col = db["users"]
posts_col = db["posts"]
likes_col = db["likes"]

security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

def serialize_post(post: dict, user_id: str = None) -> dict:
    post["_id"] = str(post["_id"])
    post["post_id"] = post["_id"]
    if user_id:
        post["liked_by_me"] = likes_col.find_one({"post_id": post["_id"], "user_id": user_id}) is not None
    return post

@app.get("/health")
def health():
    return {"status": "healthy", "service": "feed-service"}

@app.get("/feed")
def get_personalized_feed(
    page: int = 1,
    limit: int = 20,
    current_user=Depends(get_current_user)
):
    """
    Personalized feed: posts from followed users + some trending posts
    Sorted by recency with boost for engagement
    """
    user_id = current_user["sub"]
    skip = (page - 1) * limit

    # Get user's following list
    user = users_col.find_one({"_id": ObjectId(user_id)})
    following = user.get("following", []) if user else []

    # Feed = posts from followed users
    query = {"user_id": {"$in": following}} if following else {}

    posts = list(
        posts_col.find(query)
        .sort([("created_at", DESCENDING)])
        .skip(skip)
        .limit(limit)
    )

    # If no following, show all recent posts
    if not posts:
        posts = list(posts_col.find({}).sort("created_at", DESCENDING).skip(skip).limit(limit))

    return {
        "posts": [serialize_post(p, user_id) for p in posts],
        "page": page,
        "has_more": len(posts) == limit
    }

@app.get("/feed/trending")
def get_trending_feed(page: int = 1, limit: int = 20, current_user=Depends(get_current_user)):
    """Posts sorted by engagement score (likes + comments * 2)"""
    user_id = current_user["sub"]
    skip = (page - 1) * limit

    pipeline = [
        {
            "$addFields": {
                "engagement_score": {
                    "$add": [
                        "$like_count",
                        {"$multiply": ["$comment_count", 2]},
                        "$share_count"
                    ]
                }
            }
        },
        {"$sort": {"engagement_score": -1, "created_at": -1}},
        {"$skip": skip},
        {"$limit": limit}
    ]

    posts = list(posts_col.aggregate(pipeline))
    return {
        "posts": [serialize_post(p, user_id) for p in posts],
        "page": page,
        "has_more": len(posts) == limit
    }

@app.get("/feed/explore")
def get_explore_feed(page: int = 1, limit: int = 20, current_user=Depends(get_current_user)):
    """Explore: posts NOT from people you follow, recent"""
    user_id = current_user["sub"]
    skip = (page - 1) * limit

    user = users_col.find_one({"_id": ObjectId(user_id)})
    following = user.get("following", []) if user else []
    following.append(user_id)  # exclude own posts too

    posts = list(
        posts_col.find({"user_id": {"$nin": following}})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return {
        "posts": [serialize_post(p, user_id) for p in posts],
        "page": page,
        "has_more": len(posts) == limit
    }

@app.get("/feed/hashtag/{tag}")
def get_hashtag_feed(tag: str, page: int = 1, limit: int = 20, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    skip = (page - 1) * limit
    posts = list(
        posts_col.find({"hashtags": tag})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return {
        "posts": [serialize_post(p, user_id) for p in posts],
        "tag": tag,
        "page": page,
        "has_more": len(posts) == limit
    }
