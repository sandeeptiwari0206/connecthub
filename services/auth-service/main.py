from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from pymongo import MongoClient
from passlib.context import CryptContext
import jwt
import os
from datetime import datetime, timedelta
from bson import ObjectId
import re

app = FastAPI(title="ConnectHub Auth Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Config
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-jwt-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24

client = MongoClient(MONGO_URI)
db = client["connecthub"]
users_collection = db["users"]

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Models
class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: str | None = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    email: str

# Helpers
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRY_HOURS),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Routes
@app.get("/health")
def health():
    return {"status": "healthy", "service": "auth-service"}

@app.post("/signup", response_model=TokenResponse)
def signup(data: SignupRequest):
    # Clean input
    password = data.password.strip()

    # Validate password strength
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

    if len(password) > 72:
        raise HTTPException(status_code=400, detail="Password must be less than 72 characters")

    # Debug (optional - remove in production)
    print("Password length:", len(password))

    # Check existing user
    if users_collection.find_one({"email": data.email}):
        raise HTTPException(status_code=409, detail="Email already registered")

    # Create user
    user_doc = {
        "name": data.name,
        "email": data.email,
        "password_hash": hash_password(password),
        "phone": data.phone,
        "bio": "",
        "profile_picture": "",
        "followers": [],
        "following": [],
        "created_at": datetime.utcnow(),
        "is_active": True
    }

    result = users_collection.insert_one(user_doc)
    user_id = str(result.inserted_id)
    token = create_token(user_id, data.email)

    return TokenResponse(
        access_token=token,
        user_id=user_id,
        name=data.name,
        email=data.email
    )


@app.post("/login", response_model=TokenResponse)
def login(data: LoginRequest):
    user = users_collection.find_one({"email": data.email})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = str(user["_id"])
    token = create_token(user_id, data.email)

    return TokenResponse(
        access_token=token,
        user_id=user_id,
        name=user["name"],
        email=user["email"]
    )

@app.post("/verify")
def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    return {"user_id": payload["sub"], "email": payload["email"], "valid": True}

@app.post("/refresh")
def refresh_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    new_token = create_token(payload["sub"], payload["email"])
    return {"access_token": new_token, "token_type": "bearer"}
