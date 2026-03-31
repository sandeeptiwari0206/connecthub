from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import boto3
import jwt
import os
import uuid
from datetime import datetime

app = FastAPI(title="ConnectHub Media Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")
S3_BUCKET = os.getenv("S3_BUCKET", "connecthub-media")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

s3 = boto3.client("s3", region_name=AWS_REGION)
security = HTTPBearer()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/webm", "video/quicktime"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.get("/health")
def health():
    return {"status": "healthy", "service": "media-service"}

@app.post("/upload/image")
async def upload_image(file: UploadFile = File(...), current_user=Depends(get_current_user)):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, GIF, WebP images allowed")
    content = await file.read()
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail="Image too large (max 10MB)")
    ext = file.filename.split(".")[-1]
    key = f"images/{current_user['sub']}/{uuid.uuid4()}.{ext}"
    s3.put_object(Bucket=S3_BUCKET, Key=key, Body=content, ContentType=file.content_type, ACL="public-read")
    url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{key}"
    return {"url": url, "key": key, "type": "image", "size": len(content)}

@app.post("/upload/video")
async def upload_video(file: UploadFile = File(...), current_user=Depends(get_current_user)):
    if file.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(status_code=400, detail="Only MP4, WebM, QuickTime videos allowed")
    content = await file.read()
    if len(content) > MAX_VIDEO_SIZE:
        raise HTTPException(status_code=400, detail="Video too large (max 100MB)")
    ext = file.filename.split(".")[-1]
    key = f"videos/{current_user['sub']}/{uuid.uuid4()}.{ext}"
    s3.put_object(Bucket=S3_BUCKET, Key=key, Body=content, ContentType=file.content_type, ACL="public-read")
    url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{key}"
    return {"url": url, "key": key, "type": "video", "size": len(content)}

@app.delete("/media/{key:path}")
def delete_media(key: str, current_user=Depends(get_current_user)):
    # Only allow deleting own files
    if current_user["sub"] not in key:
        raise HTTPException(status_code=403, detail="Not authorized to delete this file")
    try:
        s3.delete_object(Bucket=S3_BUCKET, Key=key)
        return {"message": "Media deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/presigned-url")
def get_presigned_url(key: str, current_user=Depends(get_current_user)):
    """Generate a presigned URL for direct client upload"""
    try:
        url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": S3_BUCKET, "Key": key},
            ExpiresIn=300
        )
        return {"presigned_url": url, "key": key}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
