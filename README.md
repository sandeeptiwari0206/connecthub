# ConnectHub — Social Media Platform

A production-grade, microservices-based social media platform built with FastAPI, React, MongoDB, Docker, and Kubernetes on AWS EKS.

## 🏗️ Architecture

```
Client (React)
      ↓
API Gateway (Nginx / AWS ALB)
      ↓
┌──────────────────────────────────────────┐
│  Auth   │  User  │  Post  │    Feed      │
│ :8001   │ :8002  │ :8003  │   :8004      │
├──────────────────────────────────────────┤
│  Notification  │  Media                  │
│   :8005        │  :8006                  │
└──────────────────────────────────────────┘
      ↓
MongoDB Atlas + AWS S3
```

## 📁 Project Structure

```
connecthub/
├── services/
│   ├── auth-service/          # JWT auth, signup/login
│   ├── user-service/          # Profiles, follow/unfollow
│   ├── post-service/          # CRUD posts, likes, comments
│   ├── feed-service/          # Personalized & trending feeds
│   ├── notification-service/  # Real-time notifications
│   └── media-service/         # S3 image/video uploads
├── frontend/                  # React.js SPA
├── k8s/                       # Kubernetes manifests
│   ├── deployments/
│   ├── services/
│   ├── ingress/
│   ├── configmaps/
│   └── secrets/
├── infrastructure/
│   ├── cloudformation/        # AWS stack (VPC, EKS, ECR, S3)
│   └── nginx-gateway.conf     # Local API gateway
├── .github/workflows/         # GitHub Actions CI/CD
├── docker-compose.yml         # Local development
└── docs/
    └── DEPLOYMENT_GUIDE.txt   # Complete manual deployment steps
```

## 🚀 Quick Start (Local)

```bash
# 1. Clone and enter directory
git clone https://github.com/yourname/connecthub.git
cd connecthub

# 2. Create .env file
cp .env.example .env
# Edit .env with your AWS credentials

# 3. Start everything
docker-compose up --build

# 4. Open browser
# Frontend:  http://localhost:3000
# API Docs:  http://localhost:8001/docs (auth)
#            http://localhost:8002/docs (users)
#            http://localhost:8003/docs (posts)
```

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, React Router |
| Backend | FastAPI (Python 3.11) |
| Database | MongoDB Atlas |
| Cache | Redis (Phase 2) |
| Storage | AWS S3 |
| Container | Docker |
| Orchestration | AWS EKS (Kubernetes) |
| CI/CD | GitHub Actions |
| Infrastructure | AWS CloudFormation |
| Monitoring | Grafana + Prometheus |
| Registry | AWS ECR |
| Load Balancer | AWS ALB |

## 📖 Full Deployment Guide

See `docs/DEPLOYMENT_GUIDE.txt` for step-by-step instructions covering:
- Local Docker Compose setup
- AWS account & IAM configuration
- S3 bucket & ECR repository creation
- MongoDB Atlas setup
- CloudFormation stack deployment
- EKS cluster configuration
- Kubernetes manifests deployment
- Domain & SSL configuration
- Grafana monitoring setup
- GitHub Actions CI/CD pipeline

## 🔐 Environment Variables

| Variable | Description |
|----------|-------------|
| MONGO_URI | MongoDB Atlas connection string |
| JWT_SECRET | Secret key for JWT tokens (min 32 chars) |
| AWS_ACCESS_KEY_ID | AWS credentials |
| AWS_SECRET_ACCESS_KEY | AWS credentials |
| S3_BUCKET | S3 bucket name for media |
| AWS_REGION | AWS region (default: us-east-1) |

## 📊 API Endpoints

### Auth Service (:8001)
- POST /signup
- POST /login
- POST /verify
- POST /refresh

### User Service (:8002)
- GET  /users/{id}
- PUT  /users/me
- POST /users/{id}/follow
- POST /users/{id}/unfollow
- GET  /users/suggested/{id}

### Post Service (:8003)
- POST   /posts
- GET    /posts/{id}
- PUT    /posts/{id}
- DELETE /posts/{id}
- POST   /posts/{id}/like
- GET    /posts/{id}/comments
- POST   /posts/{id}/comments

### Feed Service (:8004)
- GET /feed              (personalized)
- GET /feed/trending     (by engagement)
- GET /feed/explore      (discovery)
- GET /feed/hashtag/{tag}

### Notification Service (:8005)
- GET  /notifications
- POST /notifications/mark-read
- GET  /notifications/unread-count

### Media Service (:8006)
- POST /upload/image
- POST /upload/video
- DELETE /media/{key}
