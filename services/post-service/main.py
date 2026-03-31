from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from pymongo import MongoClient, DESCENDING
from bson import ObjectId
import jwt
import boto3
import os
from datetime import datetime
import uuid

app = FastAPI(title="ConnectHub Post Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")
S3_BUCKET = os.getenv("S3_BUCKET", "connecthub-media")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

client = MongoClient(MONGO_URI)
db = client["connecthub"]
posts_col = db["posts"]
likes_col = db["likes"]
comments_col = db["comments"]

security = HTTPBearer()
s3_client = boto3.client("s3", region_name=AWS_REGION)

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

# Models
class CreatePostRequest(BaseModel):
    content: str
    hashtags: list[str] = []

class CommentRequest(BaseModel):
    text: str

# Routes
@app.get("/health")
def health():
    return {"status": "healthy", "service": "post-service"}

@app.post("/posts")
async def create_post(
    content: str = Form(...),
    hashtags: str = Form(""),
    file: UploadFile | None = File(None),
    current_user=Depends(get_current_user)
):
    user_id = current_user["sub"]
    media_url = None
    media_type = None

    if file:
        ext = file.filename.split(".")[-1]
        key = f"posts/{user_id}/{uuid.uuid4()}.{ext}"
        file_content = await file.read()
        s3_client.put_object(Bucket=S3_BUCKET, Key=key, Body=file_content, ContentType=file.content_type)
        media_url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{key}"
        media_type = "video" if file.content_type.startswith("video") else "image"

    tags = [t.strip().lstrip("#") for t in hashtags.split(",") if t.strip()] if hashtags else []

    post = {
        "user_id": user_id,
        "content": content,
        "media_url": media_url,
        "media_type": media_type,
        "hashtags": tags,
        "like_count": 0,
        "comment_count": 0,
        "share_count": 0,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    result = posts_col.insert_one(post)
    post["_id"] = str(result.inserted_id)
    return post

@app.get("/posts/{post_id}")
def get_post(post_id: str, current_user=Depends(get_current_user)):
    post = posts_col.find_one({"_id": ObjectId(post_id)})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return serialize_post(post, current_user["sub"])

@app.get("/posts/user/{user_id}")
def get_user_posts(user_id: str, skip: int = 0, limit: int = 20, current_user=Depends(get_current_user)):
    posts = list(posts_col.find({"user_id": user_id}).sort("created_at", DESCENDING).skip(skip).limit(limit))
    return [serialize_post(p, current_user["sub"]) for p in posts]

@app.put("/posts/{post_id}")
def update_post(post_id: str, data: CreatePostRequest, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    post = posts_col.find_one({"_id": ObjectId(post_id)})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    posts_col.update_one(
        {"_id": ObjectId(post_id)},
        {"$set": {"content": data.content, "hashtags": data.hashtags, "updated_at": datetime.utcnow()}}
    )
    return {"message": "Post updated"}

@app.delete("/posts/{post_id}")
def delete_post(post_id: str, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    post = posts_col.find_one({"_id": ObjectId(post_id)})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    posts_col.delete_one({"_id": ObjectId(post_id)})
    likes_col.delete_many({"post_id": post_id})
    comments_col.delete_many({"post_id": post_id})
    return {"message": "Post deleted"}

# Likes
@app.post("/posts/{post_id}/like")
def like_post(post_id: str, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    existing = likes_col.find_one({"post_id": post_id, "user_id": user_id})
    if existing:
        likes_col.delete_one({"_id": existing["_id"]})
        posts_col.update_one({"_id": ObjectId(post_id)}, {"$inc": {"like_count": -1}})
        return {"action": "unliked"}
    likes_col.insert_one({"post_id": post_id, "user_id": user_id, "created_at": datetime.utcnow()})
    posts_col.update_one({"_id": ObjectId(post_id)}, {"$inc": {"like_count": 1}})
    return {"action": "liked"}

# Comments
@app.get("/posts/{post_id}/comments")
def get_comments(post_id: str, skip: int = 0, limit: int = 20):
    comments = list(comments_col.find({"post_id": post_id}).sort("created_at", DESCENDING).skip(skip).limit(limit))
    for c in comments:
        c["_id"] = str(c["_id"])
    return comments

@app.post("/posts/{post_id}/comments")
def add_comment(post_id: str, data: CommentRequest, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    comment = {
        "post_id": post_id,
        "user_id": user_id,
        "text": data.text,
        "created_at": datetime.utcnow()
    }
    result = comments_col.insert_one(comment)
    posts_col.update_one({"_id": ObjectId(post_id)}, {"$inc": {"comment_count": 1}})
    comment["_id"] = str(result.inserted_id)
    return comment

@app.delete("/posts/{post_id}/comments/{comment_id}")
def delete_comment(post_id: str, comment_id: str, current_user=Depends(get_current_user)):
    user_id = current_user["sub"]
    comment = comments_col.find_one({"_id": ObjectId(comment_id)})
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    comments_col.delete_one({"_id": ObjectId(comment_id)})
    posts_col.update_one({"_id": ObjectId(post_id)}, {"$inc": {"comment_count": -1}})
    return {"message": "Comment deleted"}

# Hashtag search
@app.get("/posts/hashtag/{tag}")
def posts_by_hashtag(tag: str, skip: int = 0, limit: int = 20, current_user=Depends(get_current_user)):
    posts = list(posts_col.find({"hashtags": tag}).sort("created_at", DESCENDING).skip(skip).limit(limit))
    return [serialize_post(p, current_user["sub"]) for p in posts]

@app.get("/posts/feed/ids")
def get_posts_by_ids(ids: str, current_user=Depends(get_current_user)):
    id_list = ids.split(",")
    posts = list(posts_col.find({"_id": {"$in": [ObjectId(i) for i in id_list if i]}}))
    return [serialize_post(p, current_user["sub"]) for p in posts]
