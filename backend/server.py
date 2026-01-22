from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import bcrypt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="TradeLingo API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Serve static files (images) from /api/static/
STATIC_DIR = ROOT_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "images").mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    password_hash: str
    xp: int = 0
    level: int = 1
    completed_lessons: List[str] = Field(default_factory=list)
    subscription: str = "free"  # free, standard, pro
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    xp: int
    level: int
    completed_lessons: List[str]
    subscription: str
    rank: str

class Lesson(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    level: int
    order: int
    title: str
    description: str
    content: str
    quiz: dict
    xp_reward: int

class LessonResponse(BaseModel):
    id: str
    level: int
    order: int
    title: str
    description: str
    content: str
    quiz: dict
    xp_reward: int
    is_completed: bool = False
    is_unlocked: bool = False

class JournalEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    win: bool
    confluences: List[str] = Field(default_factory=list)
    description: str
    photo: Optional[str] = None  # Base64 image
    reflection_change: Optional[str] = None
    reflection_mistakes: Optional[str] = None
    reflection_proud: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class JournalCreate(BaseModel):
    user_id: str
    win: bool
    confluences: List[str] = Field(default_factory=list)
    description: str
    photo: Optional[str] = None
    reflection_change: Optional[str] = None
    reflection_mistakes: Optional[str] = None
    reflection_proud: Optional[str] = None

class SubscriptionUpgrade(BaseModel):
    user_id: str
    plan: str  # standard, pro

class LessonComplete(BaseModel):
    user_id: str

# ==================== HELPER FUNCTIONS ====================

def calculate_rank(xp: int) -> str:
    """Calculate user rank based on XP"""
    if xp < 500:
        return "Retail Trader"
    elif xp < 1500:
        return "Aware Trader"
    elif xp < 3000:
        return "SMC Student"
    elif xp < 6000:
        return "Pro Trader"
    else:
        return "Market Engineer"

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

def get_user_response(user_doc: dict) -> UserResponse:
    """Convert user document to UserResponse with rank"""
    return UserResponse(
        id=user_doc['id'],
        username=user_doc['username'],
        email=user_doc['email'],
        xp=user_doc['xp'],
        level=user_doc['level'],
        completed_lessons=user_doc['completed_lessons'],
        subscription=user_doc['subscription'],
        rank=calculate_rank(user_doc['xp'])
    )

# ==================== LESSONS DATA ====================

# ==================== LESSONS DATA ====================
# HOW TO EDIT:
# - Each lesson has: id, level, order, title, description, content, quiz, xp_reward
# - Quiz format: question, options (4 choices), correct (0=A, 1=B, 2=C, 3=D), explanation
# - Levels: 1-4, each with 5 lessons (20 total)

LESSONS_DATA = [
    # ========== LEVEL 1 - SMC Basics (5 lessons) ==========
    {
        "id": "l1-1",
        "level": 1,
        "order": 1,
        "title": "Lesson 1 Title",
        "description": "Lesson 1 description here",
        "content": """Lesson 1 content placed here.

Add your educational content with bullet points:
• Point 1
• Point 2
• Point 3""",
        "quiz": {
            "question": "Question placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,  # 0=A, 1=B, 2=C, 3=D
            "explanation": "Explanation of correct answer here."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-2",
        "level": 1,
        "order": 2,
        "title": "Lesson 2 Title",
        "description": "Lesson 2 description here",
        "content": """Lesson 2 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 2 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 2 here."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-3",
        "level": 1,
        "order": 3,
        "title": "Lesson 3 Title",
        "description": "Lesson 3 description here",
        "content": """Lesson 3 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 3 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 3 here."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-4",
        "level": 1,
        "order": 4,
        "title": "Lesson 4 Title",
        "description": "Lesson 4 description here",
        "content": """Lesson 4 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 4 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 4 here."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-5",
        "level": 1,
        "order": 5,
        "title": "Lesson 5 Title",
        "description": "Lesson 5 description here",
        "content": """Lesson 5 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 5 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 5 here."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-1",
        "level": 2,
        "order": 1,
        "title": "Lesson 6 Title",
        "description": "Lesson 6 description here",
        "content": """Lesson 6 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 6 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 6 here."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-2",
        "level": 2,
        "order": 2,
        "title": "Lesson 7 Title",
        "description": "Lesson 7 description here",
        "content": """Lesson 7 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 7 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 7 here."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-3",
        "level": 2,
        "order": 3,
        "title": "Lesson 8 Title",
        "description": "Lesson 8 description here",
        "content": """Lesson 8 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 8 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 8 here."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-4",
        "level": 2,
        "order": 4,
        "title": "Lesson 9 Title",
        "description": "Lesson 9 description here",
        "content": """Lesson 9 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 9 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 9 here."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-5",
        "level": 2,
        "order": 5,
        "title": "Lesson 10 Title",
        "description": "Lesson 10 description here",
        "content": """Lesson 10 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 10 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 10 here."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-1",
        "level": 3,
        "order": 1,
        "title": "Lesson 11 Title",
        "description": "Lesson 11 description here",
        "content": """Lesson 11 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 11 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 11 here."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-2",
        "level": 3,
        "order": 2,
        "title": "Lesson 12 Title",
        "description": "Lesson 12 description here",
        "content": """Lesson 12 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 12 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 12 here."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-3",
        "level": 3,
        "order": 3,
        "title": "Lesson 13 Title",
        "description": "Lesson 13 description here",
        "content": """Lesson 13 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 13 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 13 here."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-4",
        "level": 3,
        "order": 4,
        "title": "Lesson 14 Title",
        "description": "Lesson 14 description here",
        "content": """Lesson 14 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 14 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 14 here."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-5",
        "level": 3,
        "order": 5,
        "title": "Lesson 15 Title",
        "description": "Lesson 15 description here",
        "content": """Lesson 15 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 15 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 15 here."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-1",
        "level": 4,
        "order": 1,
        "title": "Lesson 16 Title",
        "description": "Lesson 16 description here",
        "content": """Lesson 16 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 16 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 16 here."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-2",
        "level": 4,
        "order": 2,
        "title": "Lesson 17 Title",
        "description": "Lesson 17 description here",
        "content": """Lesson 17 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 17 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 17 here."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-3",
        "level": 4,
        "order": 3,
        "title": "Lesson 18 Title",
        "description": "Lesson 18 description here",
        "content": """Lesson 18 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 18 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 18 here."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-4",
        "level": 4,
        "order": 4,
        "title": "Lesson 19 Title",
        "description": "Lesson 19 description here",
        "content": """Lesson 19 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 19 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 19 here."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-5",
        "level": 4,
        "order": 5,
        "title": "Lesson 20 Title",
        "description": "Lesson 20 description here",
        "content": """Lesson 20 content placed here.

Add your educational content here.""",
        "quiz": {
            "question": "Question 20 placed here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation for question 20 here."
        },
        "xp_reward": 30
    }
]

# Prop Firm Ads Data
PROP_FIRM_ADS = [
    {
        "id": "apex",
        "name": "Apex Trader Funding",
        "description": "Get funded up to $300K. No minimum trading days!",
        "url": "https://apextraderfunding.com",
        "discount": "Use code TRADELINGO for 80% off"
    },
    {
        "id": "topstep",
        "name": "TopStep",
        "description": "Trade the combine, get funded. Trusted by 100K+ traders.",
        "url": "https://topstep.com",
        "discount": "Start your journey today!"
    },
    {
        "id": "tradeify",
        "name": "Tradeify",
        "description": "Fast funding, keep up to 90% of profits.",
        "url": "https://tradeify.com",
        "discount": "Special offer for TradeLingo users"
    }
]

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    """Register a new user"""
    # Check if email already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Check if username exists
    existing_username = await db.users.find_one({"username": user_data.username})
    if existing_username:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create new user
    user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )
    
    user_dict = user.model_dump()
    user_dict['created_at'] = user_dict['created_at'].isoformat()
    
    await db.users.insert_one(user_dict)
    
    logger.info(f"New user registered: {user_data.email}")
    return get_user_response(user_dict)

@api_router.post("/auth/login", response_model=UserResponse)
async def login(login_data: UserLogin):
    """Login user"""
    user = await db.users.find_one({"email": login_data.email})
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(login_data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    logger.info(f"User logged in: {login_data.email}")
    return get_user_response(user)

# ==================== USER ROUTES ====================

@api_router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """Get user by ID"""
    user = await db.users.find_one({"id": user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return get_user_response(user)

# ==================== LESSON ROUTES ====================

@api_router.get("/lessons")
async def get_lessons(user_id: Optional[str] = None):
    """Get all lessons with optional user progress"""
    lessons = []
    completed_lessons = []
    
    if user_id:
        user = await db.users.find_one({"id": user_id})
        if user:
            completed_lessons = user.get('completed_lessons', [])
    
    for i, lesson in enumerate(LESSONS_DATA):
        # Determine if lesson is unlocked
        is_unlocked = False
        if i == 0:
            is_unlocked = True  # First lesson always unlocked
        elif i > 0:
            prev_lesson_id = LESSONS_DATA[i-1]['id']
            is_unlocked = prev_lesson_id in completed_lessons
        
        lessons.append({
            **lesson,
            "is_completed": lesson['id'] in completed_lessons,
            "is_unlocked": is_unlocked
        })
    
    return lessons

@api_router.get("/lessons/{lesson_id}")
async def get_lesson(lesson_id: str, user_id: Optional[str] = None):
    """Get a specific lesson"""
    lesson = next((l for l in LESSONS_DATA if l['id'] == lesson_id), None)
    
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    is_completed = False
    is_unlocked = True
    
    if user_id:
        user = await db.users.find_one({"id": user_id})
        if user:
            completed_lessons = user.get('completed_lessons', [])
            is_completed = lesson_id in completed_lessons
            
            # Check if previous lesson is completed
            lesson_index = LESSONS_DATA.index(lesson)
            if lesson_index > 0:
                prev_lesson_id = LESSONS_DATA[lesson_index - 1]['id']
                is_unlocked = prev_lesson_id in completed_lessons or is_completed
    
    return {
        **lesson,
        "is_completed": is_completed,
        "is_unlocked": is_unlocked
    }

@api_router.post("/lessons/{lesson_id}/complete")
async def complete_lesson(lesson_id: str, data: LessonComplete):
    """Complete a lesson and award XP"""
    lesson = next((l for l in LESSONS_DATA if l['id'] == lesson_id), None)
    
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    user = await db.users.find_one({"id": data.user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already completed
    if lesson_id in user.get('completed_lessons', []):
        return {
            "message": "Lesson already completed",
            "xp_gained": 0,
            "total_xp": user['xp'],
            "level": user['level'],
            "rank": calculate_rank(user['xp'])
        }
    
    # Update user
    new_xp = user['xp'] + lesson['xp_reward']
    new_level = (new_xp // 100) + 1
    completed_lessons = user.get('completed_lessons', []) + [lesson_id]
    
    await db.users.update_one(
        {"id": data.user_id},
        {
            "$set": {
                "xp": new_xp,
                "level": new_level,
                "completed_lessons": completed_lessons
            }
        }
    )
    
    logger.info(f"User {data.user_id} completed lesson {lesson_id}, gained {lesson['xp_reward']} XP")
    
    return {
        "message": "Lesson completed!",
        "xp_gained": lesson['xp_reward'],
        "total_xp": new_xp,
        "level": new_level,
        "rank": calculate_rank(new_xp)
    }

# ==================== JOURNAL ROUTES ====================

@api_router.get("/journal/{user_id}")
async def get_journal_entries(user_id: str):
    """Get all journal entries for a user"""
    entries = await db.journal.find({"user_id": user_id}).sort("created_at", -1).to_list(1000)
    
    for entry in entries:
        if '_id' in entry:
            del entry['_id']
        if isinstance(entry.get('created_at'), str):
            entry['created_at'] = datetime.fromisoformat(entry['created_at'])
    
    return entries

@api_router.post("/journal")
async def create_journal_entry(entry_data: JournalCreate):
    """Create a new journal entry"""
    entry = JournalEntry(**entry_data.model_dump())
    
    entry_dict = entry.model_dump()
    entry_dict['created_at'] = entry_dict['created_at'].isoformat()
    
    await db.journal.insert_one(entry_dict)
    
    # Remove MongoDB's _id from response
    if '_id' in entry_dict:
        del entry_dict['_id']
    
    logger.info(f"New journal entry created for user {entry_data.user_id}")
    
    return entry_dict

@api_router.delete("/journal/{entry_id}")
async def delete_journal_entry(entry_id: str):
    """Delete a journal entry"""
    result = await db.journal.delete_one({"id": entry_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    return {"message": "Entry deleted"}

# ==================== SUBSCRIPTION ROUTES ====================

@api_router.post("/subscription/upgrade")
async def upgrade_subscription(data: SubscriptionUpgrade):
    """Upgrade user subscription"""
    if data.plan not in ['standard', 'pro']:
        raise HTTPException(status_code=400, detail="Invalid plan")
    
    user = await db.users.find_one({"id": data.user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"subscription": data.plan}}
    )
    
    logger.info(f"User {data.user_id} upgraded to {data.plan}")
    
    return {"message": f"Upgraded to {data.plan}", "subscription": data.plan}

# ==================== PROP FIRM ADS ====================

@api_router.get("/ads/propfirms")
async def get_prop_firm_ads():
    """Get prop firm advertisements"""
    return PROP_FIRM_ADS

# ==================== INIT DATA ROUTE ====================

@api_router.post("/init-lessons")
async def init_lessons():
    """Initialize lessons in database (for reference)"""
    return {"message": "Lessons are stored in memory", "count": len(LESSONS_DATA)}

# ==================== SECURITY MODELS ====================

class PasswordChangeRequest(BaseModel):
    user_id: str
    current_password: str
    new_password: str
    confirm_password: str

class TwoFactorEnableRequest(BaseModel):
    user_id: str
    email: EmailStr

class TwoFactorVerifyRequest(BaseModel):
    user_id: str
    otp_code: str

class TwoFactorDisableRequest(BaseModel):
    user_id: str
    password: str

class Session(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    device_info: str = "Unknown Device"
    ip_address: str = "Unknown"
    location: str = "Unknown"
    is_current: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SecurityLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    event_type: str  # password_change, login, logout, 2fa_enabled, 2fa_disabled, session_logout
    description: str
    ip_address: str = "Unknown"
    device_info: str = "Unknown"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TwoFactorSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    is_enabled: bool = False
    backup_codes: List[str] = Field(default_factory=list)
    pending_otp: Optional[str] = None
    otp_expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ==================== SECURITY HELPER FUNCTIONS ====================

import secrets
import random
from datetime import timedelta

def generate_otp() -> str:
    """Generate a 6-digit OTP code"""
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

def generate_backup_codes(count: int = 8) -> List[str]:
    """Generate backup codes for 2FA recovery"""
    return [secrets.token_hex(4).upper() for _ in range(count)]

async def log_security_event(user_id: str, event_type: str, description: str, ip_address: str = "Unknown", device_info: str = "Unknown"):
    """Log a security event"""
    log_entry = SecurityLog(
        user_id=user_id,
        event_type=event_type,
        description=description,
        ip_address=ip_address,
        device_info=device_info
    )
    log_dict = log_entry.model_dump()
    log_dict['created_at'] = log_dict['created_at'].isoformat()
    await db.security_logs.insert_one(log_dict)
    logger.info(f"Security event logged: {event_type} for user {user_id}")

async def create_session(user_id: str, device_info: str = "Web Browser", ip_address: str = "Unknown", is_current: bool = True) -> str:
    """Create a new session for user"""
    session = Session(
        user_id=user_id,
        device_info=device_info,
        ip_address=ip_address,
        is_current=is_current
    )
    session_dict = session.model_dump()
    session_dict['created_at'] = session_dict['created_at'].isoformat()
    session_dict['last_active'] = session_dict['last_active'].isoformat()
    await db.sessions.insert_one(session_dict)
    return session.id

# ==================== SECURITY ROUTES ====================

@api_router.post("/security/change-password")
async def change_password(data: PasswordChangeRequest):
    """Change user password"""
    # Validate new password confirmation
    if data.new_password != data.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match")
    
    # Validate password length
    if len(data.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    # Get user
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify current password
    if not verify_password(data.current_password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    
    # Check new password is different
    if verify_password(data.new_password, user['password_hash']):
        raise HTTPException(status_code=400, detail="New password must be different from current password")
    
    # Update password
    new_hash = hash_password(data.new_password)
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"password_hash": new_hash}}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="password_change",
        description="Password was changed successfully"
    )
    
    logger.info(f"Password changed for user {data.user_id}")
    return {"message": "Password changed successfully"}

@api_router.post("/security/2fa/enable")
async def enable_2fa(data: TwoFactorEnableRequest):
    """Enable 2FA - sends OTP to email"""
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already enabled
    existing_2fa = await db.two_factor.find_one({"user_id": data.user_id})
    if existing_2fa and existing_2fa.get('is_enabled'):
        raise HTTPException(status_code=400, detail="2FA is already enabled")
    
    # Generate OTP
    otp = generate_otp()
    otp_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    # Store or update 2FA settings
    if existing_2fa:
        await db.two_factor.update_one(
            {"user_id": data.user_id},
            {"$set": {
                "pending_otp": otp,
                "otp_expires_at": otp_expires.isoformat()
            }}
        )
    else:
        backup_codes = generate_backup_codes()
        two_fa = TwoFactorSettings(
            user_id=data.user_id,
            is_enabled=False,
            backup_codes=backup_codes,
            pending_otp=otp,
            otp_expires_at=otp_expires
        )
        two_fa_dict = two_fa.model_dump()
        two_fa_dict['created_at'] = two_fa_dict['created_at'].isoformat()
        two_fa_dict['otp_expires_at'] = two_fa_dict['otp_expires_at'].isoformat() if two_fa_dict['otp_expires_at'] else None
        await db.two_factor.insert_one(two_fa_dict)
    
    # In production, send OTP via email. For now, return it (demo purposes)
    logger.info(f"2FA OTP generated for user {data.user_id}: {otp}")
    
    return {
        "message": "OTP sent to your email",
        "otp_demo": otp,  # Remove in production - only for demo
        "expires_in_minutes": 10
    }

@api_router.post("/security/2fa/verify")
async def verify_2fa(data: TwoFactorVerifyRequest):
    """Verify OTP to complete 2FA setup"""
    two_fa = await db.two_factor.find_one({"user_id": data.user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA setup not initiated")
    
    # Check if OTP expired
    if two_fa.get('otp_expires_at'):
        expires_at = datetime.fromisoformat(two_fa['otp_expires_at'].replace('Z', '+00:00')) if isinstance(two_fa['otp_expires_at'], str) else two_fa['otp_expires_at']
        if datetime.now(timezone.utc) > expires_at:
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")
    
    # Verify OTP
    if two_fa.get('pending_otp') != data.otp_code:
        raise HTTPException(status_code=400, detail="Invalid OTP code")
    
    # Enable 2FA
    await db.two_factor.update_one(
        {"user_id": data.user_id},
        {"$set": {
            "is_enabled": True,
            "pending_otp": None,
            "otp_expires_at": None
        }}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="2fa_enabled",
        description="Two-factor authentication was enabled"
    )
    
    logger.info(f"2FA enabled for user {data.user_id}")
    return {
        "message": "2FA enabled successfully",
        "backup_codes": two_fa.get('backup_codes', [])
    }

@api_router.post("/security/2fa/disable")
async def disable_2fa(data: TwoFactorDisableRequest):
    """Disable 2FA with password verification"""
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify password
    if not verify_password(data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Incorrect password")
    
    # Check if 2FA exists
    two_fa = await db.two_factor.find_one({"user_id": data.user_id})
    if not two_fa or not two_fa.get('is_enabled'):
        raise HTTPException(status_code=400, detail="2FA is not enabled")
    
    # Disable 2FA
    await db.two_factor.update_one(
        {"user_id": data.user_id},
        {"$set": {"is_enabled": False}}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="2fa_disabled",
        description="Two-factor authentication was disabled"
    )
    
    logger.info(f"2FA disabled for user {data.user_id}")
    return {"message": "2FA disabled successfully"}

@api_router.get("/security/2fa/status/{user_id}")
async def get_2fa_status(user_id: str):
    """Get 2FA status for user"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        return {"is_enabled": False, "has_backup_codes": False}
    
    return {
        "is_enabled": two_fa.get('is_enabled', False),
        "has_backup_codes": len(two_fa.get('backup_codes', [])) > 0
    }

@api_router.get("/security/2fa/backup-codes/{user_id}")
async def get_backup_codes(user_id: str):
    """Get backup codes for 2FA recovery"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA not configured")
    
    return {"backup_codes": two_fa.get('backup_codes', [])}

@api_router.post("/security/2fa/regenerate-codes/{user_id}")
async def regenerate_backup_codes(user_id: str):
    """Regenerate backup codes"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA not configured")
    
    new_codes = generate_backup_codes()
    await db.two_factor.update_one(
        {"user_id": user_id},
        {"$set": {"backup_codes": new_codes}}
    )
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="backup_codes_regenerated",
        description="2FA backup codes were regenerated"
    )
    
    return {"backup_codes": new_codes, "message": "Backup codes regenerated"}

@api_router.get("/security/sessions/{user_id}")
async def get_sessions(user_id: str):
    """Get all active sessions for user"""
    sessions = await db.sessions.find({"user_id": user_id}).sort("last_active", -1).to_list(100)
    
    for session in sessions:
        if '_id' in session:
            del session['_id']
    
    return sessions

@api_router.post("/security/sessions/create")
async def create_new_session(user_id: str, device_info: str = "Web Browser", ip_address: str = "Unknown"):
    """Create a new session (called during login)"""
    session_id = await create_session(user_id, device_info, ip_address, True)
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="login",
        description=f"New login from {device_info}",
        ip_address=ip_address,
        device_info=device_info
    )
    
    return {"session_id": session_id}

@api_router.post("/security/sessions/logout-all/{user_id}")
async def logout_all_sessions(user_id: str):
    """Logout from all devices"""
    result = await db.sessions.delete_many({"user_id": user_id})
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="logout_all",
        description=f"Logged out from all {result.deleted_count} sessions"
    )
    
    logger.info(f"User {user_id} logged out from all sessions")
    return {"message": f"Logged out from {result.deleted_count} sessions"}

@api_router.delete("/security/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a specific session"""
    session = await db.sessions.find_one({"id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    await db.sessions.delete_one({"id": session_id})
    
    # Log security event
    await log_security_event(
        user_id=session['user_id'],
        event_type="session_logout",
        description="Logged out from a specific session"
    )
    
    return {"message": "Session terminated"}

@api_router.get("/security/activity/{user_id}")
async def get_security_activity(user_id: str, limit: int = 50):
    """Get security activity log for user"""
    logs = await db.security_logs.find({"user_id": user_id}).sort("created_at", -1).to_list(limit)
    
    for log in logs:
        if '_id' in log:
            del log['_id']
    
    return logs

# ==================== CURRICULUM ROUTES (NEW LEARNING SYSTEM) ====================

from curriculum import (
    CURRICULUM_STRUCTURE,
    get_all_categories,
    get_category_by_id,
    generate_exercises_with_ai,
    generate_fallback_exercises
)

class ExerciseComplete(BaseModel):
    user_id: str
    exercise_id: str
    is_correct: bool

@api_router.get("/curriculum/tiers")
async def get_curriculum_tiers():
    """Get all curriculum tiers with categories"""
    result = []
    for tier_id, tier_data in CURRICULUM_STRUCTURE.items():
        result.append({
            "id": tier_id,
            "name": tier_data['name'],
            "order": tier_data['order'],
            "categories": tier_data['categories']
        })
    return sorted(result, key=lambda x: x['order'])

@api_router.get("/curriculum/categories")
async def get_categories():
    """Get all categories with metadata"""
    return get_all_categories()

@api_router.get("/curriculum/categories/{category_id}")
async def get_category(category_id: str):
    """Get a specific category"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category

@api_router.get("/curriculum/categories/{category_id}/levels")
async def get_category_levels(category_id: str, user_id: Optional[str] = None):
    """Get all levels for a category with user progress"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Get user progress if user_id provided
    user_progress = {}
    if user_id:
        progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
        if progress:
            user_progress = progress.get('levels', {})
    
    levels = []
    for level_num in range(1, 11):
        level_key = str(level_num)
        level_progress = user_progress.get(level_key, {})
        completed_exercises = level_progress.get('completed', 0)
        
        # Level is unlocked if it's level 1 OR previous level has 10 completed
        is_unlocked = level_num == 1
        if level_num > 1:
            prev_level_progress = user_progress.get(str(level_num - 1), {})
            is_unlocked = prev_level_progress.get('completed', 0) >= 10
        
        levels.append({
            "level": level_num,
            "category_id": category_id,
            "total_exercises": 10,
            "completed_exercises": completed_exercises,
            "is_completed": completed_exercises >= 10,
            "is_unlocked": is_unlocked,
            "xp_per_exercise": 5 + (level_num * 2)
        })
    
    return levels

@api_router.get("/curriculum/categories/{category_id}/levels/{level}/exercises")
async def get_level_exercises(category_id: str, level: int, user_id: Optional[str] = None):
    """Get exercises for a specific level - generates if not cached"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    if level < 1 or level > 10:
        raise HTTPException(status_code=400, detail="Level must be between 1 and 10")
    
    # Check if exercises are cached in DB
    cache_key = f"{category_id}-level-{level}"
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    
    if cached and cached.get('exercises'):
        exercises = cached['exercises']
    else:
        # Generate exercises
        logger.info(f"Generating exercises for {category_id} level {level}")
        exercises = await generate_exercises_with_ai(category_id, category['name'], level)
        
        # Cache the exercises
        await db.curriculum_exercises.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "cache_key": cache_key,
                "category_id": category_id,
                "level": level,
                "exercises": exercises,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
    
    # Add user completion status if user_id provided
    if user_id:
        progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
        completed_ids = []
        if progress:
            level_progress = progress.get('levels', {}).get(str(level), {})
            completed_ids = level_progress.get('completed_exercises', [])
        
        for ex in exercises:
            ex['is_completed'] = ex.get('id') in completed_ids
    
    return exercises

class ExerciseImageUpdate(BaseModel):
    exercise_id: str
    image_url: str

@api_router.put("/curriculum/exercises/{exercise_id}/image")
async def update_exercise_image(exercise_id: str, data: ExerciseImageUpdate):
    """Update the image URL for a specific exercise"""
    # Parse exercise ID: category-Llevel-Eexercise (e.g., candlesticks-L1-E1)
    parts = exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])
    level_part = parts[-2]
    exercise_part = parts[-1]
    
    if not level_part.startswith('L') or not exercise_part.startswith('E'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    exercise_num = int(exercise_part[1:])
    
    cache_key = f"{category_id}-level-{level}"
    
    # Get cached exercises
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    if not cached or not cached.get('exercises'):
        raise HTTPException(status_code=404, detail="Exercises not found. Generate them first by accessing the level.")
    
    exercises = cached['exercises']
    
    # Find and update the specific exercise
    updated = False
    for ex in exercises:
        if ex.get('id') == exercise_id or ex.get('exercise_number') == exercise_num:
            ex['image_url'] = data.image_url
            ex['custom_image'] = True
            updated = True
            break
    
    if not updated:
        raise HTTPException(status_code=404, detail=f"Exercise {exercise_id} not found")
    
    # Save back to database
    await db.curriculum_exercises.update_one(
        {"cache_key": cache_key},
        {"$set": {"exercises": exercises, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    logger.info(f"Updated image for exercise {exercise_id}")
    return {"message": "Image updated successfully", "exercise_id": exercise_id, "image_url": data.image_url}

@api_router.get("/curriculum/exercises/{exercise_id}")
async def get_single_exercise(exercise_id: str):
    """Get a single exercise by ID"""
    parts = exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])
    level_part = parts[-2]
    
    if not level_part.startswith('L'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    cache_key = f"{category_id}-level-{level}"
    
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    if not cached or not cached.get('exercises'):
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    for ex in cached['exercises']:
        if ex.get('id') == exercise_id:
            return ex
    
    raise HTTPException(status_code=404, detail="Exercise not found")

@api_router.post("/curriculum/exercises/complete")
async def complete_exercise(data: ExerciseComplete):
    """Mark an exercise as complete and award XP"""
    # Parse exercise ID: category-Llevel-Eexercise
    parts = data.exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])  # Handle category IDs with hyphens
    level_part = parts[-2]  # e.g., "L1"
    
    if not level_part.startswith('L'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    
    # Get user
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get or create progress document
    progress = await db.curriculum_progress.find_one({"user_id": data.user_id, "category_id": category_id})
    
    if not progress:
        progress = {
            "user_id": data.user_id,
            "category_id": category_id,
            "levels": {},
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    
    level_key = str(level)
    if level_key not in progress.get('levels', {}):
        progress['levels'] = progress.get('levels', {})
        progress['levels'][level_key] = {
            "completed": 0,
            "completed_exercises": [],
            "correct_count": 0
        }
    
    level_progress = progress['levels'][level_key]
    
    # Check if already completed
    if data.exercise_id in level_progress.get('completed_exercises', []):
        return {
            "message": "Exercise already completed",
            "xp_gained": 0,
            "total_xp": user['xp'],
            "level_completed": level_progress['completed'],
            "is_level_complete": level_progress['completed'] >= 10
        }
    
    # Mark as complete
    level_progress['completed_exercises'] = level_progress.get('completed_exercises', []) + [data.exercise_id]
    level_progress['completed'] = len(level_progress['completed_exercises'])
    if data.is_correct:
        level_progress['correct_count'] = level_progress.get('correct_count', 0) + 1
    
    # Calculate XP (only if correct)
    xp_reward = (5 + (level * 2)) if data.is_correct else 2  # Partial XP for wrong answers
    
    # Update user XP
    new_xp = user['xp'] + xp_reward
    new_level = (new_xp // 100) + 1
    
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"xp": new_xp, "level": new_level}}
    )
    
    # Update progress
    progress['levels'][level_key] = level_progress
    progress['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.curriculum_progress.update_one(
        {"user_id": data.user_id, "category_id": category_id},
        {"$set": progress},
        upsert=True
    )
    
    logger.info(f"User {data.user_id} completed exercise {data.exercise_id}, XP: +{xp_reward}")
    
    return {
        "message": "Exercise completed!",
        "xp_gained": xp_reward,
        "total_xp": new_xp,
        "user_level": new_level,
        "level_completed": level_progress['completed'],
        "is_level_complete": level_progress['completed'] >= 10,
        "is_correct": data.is_correct,
        "rank": calculate_rank(new_xp)
    }

@api_router.get("/curriculum/progress/{user_id}")
async def get_user_curriculum_progress(user_id: str):
    """Get overall curriculum progress for a user"""
    progress_docs = await db.curriculum_progress.find({"user_id": user_id}).to_list(100)
    
    result = {}
    for doc in progress_docs:
        if '_id' in doc:
            del doc['_id']
        category_id = doc['category_id']
        
        total_completed = 0
        for level_data in doc.get('levels', {}).values():
            total_completed += level_data.get('completed', 0)
        
        result[category_id] = {
            "category_id": category_id,
            "levels_progress": doc.get('levels', {}),
            "total_completed": total_completed,
            "total_exercises": 100,  # 10 levels × 10 exercises
            "completion_percentage": (total_completed / 100) * 100
        }
    
    return result

@api_router.get("/curriculum/progress/{user_id}/{category_id}")
async def get_category_progress(user_id: str, category_id: str):
    """Get progress for a specific category"""
    progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
    
    if not progress:
        return {
            "category_id": category_id,
            "levels_progress": {},
            "total_completed": 0,
            "total_exercises": 100
        }
    
    if '_id' in progress:
        del progress['_id']
    
    total_completed = 0
    for level_data in progress.get('levels', {}).values():
        total_completed += level_data.get('completed', 0)
    
    return {
        "category_id": category_id,
        "levels_progress": progress.get('levels', {}),
        "total_completed": total_completed,
        "total_exercises": 100
    }

# ==================== ROOT & HEALTH ====================

@api_router.get("/")
async def root():
    return {"message": "TradeLingo API", "version": "1.0.0"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# ==================== INTERACTIVE CHART EXERCISES ====================

from interactive_exercises import get_interactive_exercises, validate_click_answer

class InteractiveAnswerSubmit(BaseModel):
    user_id: str
    exercise_id: str
    clicked_price: float
    clicked_time: Optional[str] = None
    zone_high: Optional[float] = None  # For FVG drawing
    zone_low: Optional[float] = None   # For FVG drawing

@api_router.get("/interactive/exercises/{category_id}/level/{level}")
async def get_interactive_level_exercises(category_id: str, level: int, user_id: Optional[str] = None):
    """Get interactive chart exercises for a category and level"""
    if level < 1 or level > 10:
        raise HTTPException(status_code=400, detail="Level must be between 1 and 10")
    
    # Check cache first
    cache_key = f"interactive-{category_id}-level-{level}"
    cached = await db.interactive_exercises.find_one({"cache_key": cache_key})
    
    if cached and cached.get("exercises"):
        exercises = cached["exercises"]
    else:
        # Generate exercises
        exercises = get_interactive_exercises(category_id, level)
        
        # Cache them
        await db.interactive_exercises.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "cache_key": cache_key,
                "category_id": category_id,
                "level": level,
                "exercises": exercises,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
    
    # Add user progress if user_id provided
    if user_id:
        progress = await db.interactive_progress.find_one({
            "user_id": user_id,
            "category_id": category_id
        })
        completed_ids = []
        if progress:
            level_progress = progress.get("levels", {}).get(str(level), {})
            completed_ids = level_progress.get("completed_exercises", [])
        
        for ex in exercises:
            ex["is_completed"] = ex.get("id") in completed_ids
    
    return exercises

@api_router.post("/interactive/exercises/submit")
async def submit_interactive_answer(data: InteractiveAnswerSubmit):
    """Submit an answer for an interactive exercise"""
    import re
    
    # Parse exercise ID - format: category_id-L{level}-E{num}
    # Example: smc_entry_models-L1-E1 or candlesticks-L1-E1
    match = re.match(r'^(.+)-L(\d+)-E(\d+)$', data.exercise_id)
    if not match:
        raise HTTPException(status_code=400, detail=f"Invalid exercise ID format: {data.exercise_id}")
    
    category_id = match.group(1)
    level = int(match.group(2))
    
    # Get the exercise
    cache_key = f"interactive-{category_id}-level-{level}"
    cached = await db.interactive_exercises.find_one({"cache_key": cache_key})
    
    if not cached:
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    exercise = next((e for e in cached["exercises"] if e["id"] == data.exercise_id), None)
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    # Validate the answer (with optional zone data for FVG)
    result = validate_click_answer(
        exercise, 
        data.clicked_price, 
        data.clicked_time,
        zone_high=data.zone_high,
        zone_low=data.zone_low
    )
    
    # Update user progress
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    xp_gained = 0
    if result["is_correct"]:
        # Get or create progress
        progress = await db.interactive_progress.find_one({
            "user_id": data.user_id,
            "category_id": category_id
        })
        
        if not progress:
            progress = {
                "user_id": data.user_id,
                "category_id": category_id,
                "levels": {}
            }
        
        level_key = str(level)
        if level_key not in progress.get("levels", {}):
            progress["levels"] = progress.get("levels", {})
            progress["levels"][level_key] = {
                "completed": 0,
                "completed_exercises": []
            }
        
        level_progress = progress["levels"][level_key]
        
        # Check if not already completed
        if data.exercise_id not in level_progress.get("completed_exercises", []):
            level_progress["completed_exercises"] = level_progress.get("completed_exercises", []) + [data.exercise_id]
            level_progress["completed"] = len(level_progress["completed_exercises"])
            
            # Award XP
            xp_gained = exercise.get("xp_reward", 10)
            new_xp = user["xp"] + xp_gained
            new_level = (new_xp // 100) + 1
            
            await db.users.update_one(
                {"id": data.user_id},
                {"$set": {"xp": new_xp, "level": new_level}}
            )
            
            # Save progress
            await db.interactive_progress.update_one(
                {"user_id": data.user_id, "category_id": category_id},
                {"$set": progress},
                upsert=True
            )
    
    return {
        **result,
        "xp_gained": xp_gained,
        "exercise_id": data.exercise_id
    }

@api_router.get("/interactive/progress/{user_id}")
async def get_interactive_progress(user_id: str):
    """Get user's interactive exercise progress"""
    progress_docs = await db.interactive_progress.find({"user_id": user_id}).to_list(100)
    
    result = {}
    for doc in progress_docs:
        if "_id" in doc:
            del doc["_id"]
        category_id = doc.get("category_id")
        if category_id:
            total_completed = sum(
                level_data.get("completed", 0)
                for level_data in doc.get("levels", {}).values()
            )
            result[category_id] = {
                "levels": doc.get("levels", {}),
                "total_completed": total_completed,
                "completion_percentage": (total_completed / 100) * 100
            }
    
    return result

# Include the router in the main app
app.include_router(api_router)

# Mount static files AFTER router so images are served at /api/static/images/
app.mount("/api/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
