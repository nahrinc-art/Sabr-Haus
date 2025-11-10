from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
from dotenv import load_dotenv
from pathlib import Path
import os
import logging
import uuid
from openai import AsyncOpenAI

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Security configuration
SECRET_KEY = os.getenv("SECRET_KEY", "bubu-app-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 43200  # 30 days

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# DIRECT OpenAI API connection with your API key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Create the main app
app = FastAPI(title="The Bubu App API")
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfile(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    bio: Optional[str] = None
    spiritual_goals: Optional[str] = None
    profile_picture: Optional[str] = None
    privacy_settings: Dict[str, str] = Field(default_factory=lambda: {
        "profile": "public",  # public, friends, private
        "journal": "private",
        "activity": "friends"
    })

class UserPreferences(BaseModel):
    morning_reminder: str = "08:00"
    evening_reminder: str = "20:00"
    notifications_enabled: bool = True
    spiritual_focus: List[str] = Field(default_factory=list)  # patience, gratitude, mindfulness, etc.

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    bio: Optional[str] = None
    profile_picture: Optional[str] = None  # base64 encoded
    city: Optional[str] = None
    birthday: Optional[str] = None  # Format: YYYY-MM-DD
    phone_number: Optional[str] = None
    preferences: Optional[UserPreferences] = None
    privacy: Optional[Dict[str, str]] = None

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    bio: Optional[str] = None
    profile_picture: Optional[str] = None
    phone_number: Optional[str] = None  # For contact sync
    city: Optional[str] = None  # For prayer times and local connections
    birthday: Optional[str] = None  # Format: YYYY-MM-DD
    hashed_password: str
    preferences: Dict[str, Any] = Field(default_factory=lambda: {
        "morning_reminder": "08:00",
        "evening_reminder": "20:00",
        "notifications_enabled": True,
        "spiritual_focus": []
    })
    privacy: Dict[str, str] = Field(default_factory=lambda: {
        "profile": "friends",  # public, friends, private
        "location": "private",
        "birthday": "private"
    })
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    role: str  # 'user' or 'assistant'
    content: str
    suggested_resources: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    message: str
    suggested_resources: List[str] = Field(default_factory=list)

class ResourceType(str):
    AYAH = "ayah"
    HADITH = "hadith"
    STORY = "story"
    DUA = "dua"

class Resource(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str
    title: str
    arabic_text: Optional[str] = None
    transliteration: Optional[str] = None
    translation: str
    context: Optional[str] = None
    reference: Optional[str] = None
    prompt: Optional[str] = None  # Reflection question/prompt
    tags: List[str] = Field(default_factory=list)
    theme: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserFavorite(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    resource_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class JournalEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    content: str
    mood: Optional[str] = None  # Happy, Grateful, Stressed, Anxious, Peaceful, etc.
    spiritual_tags: List[str] = Field(default_factory=list)  # Prayed, Reflected, Practiced Sabr, etc.
    created_at: datetime = Field(default_factory=datetime.utcnow)

class JournalCreate(BaseModel):
    content: str
    mood: Optional[str] = None
    spiritual_tags: List[str] = Field(default_factory=list)

class DailyReminder(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    time: str  # Format: "HH:MM"
    content_type: str  # ayah, hadith, story, reflection
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ReminderCreate(BaseModel):
    time: str
    content_type: str
    enabled: bool = True

class Goal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    category: str  # spiritual, emotional, practical
    frequency: str  # daily, weekly, monthly
    target_count: int = 1
    completed_count: int = 0
    current_streak: int = 0
    longest_streak: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_completed: Optional[datetime] = None

class GoalCreate(BaseModel):
    title: str
    category: str
    frequency: str
    target_count: int = 1

class GoalCompletion(BaseModel):
    goal_id: str
    completed_at: datetime = Field(default_factory=datetime.utcnow)

# ==================== AUTHENTICATION ====================

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise credentials_exception
    return user

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    hashed_password = pwd_context.hash(user_data.password)
    user = User(
        email=user_data.email,
        name=user_data.name,
        hashed_password=hashed_password,
        preferences={
            "morning_reminder": "08:00",
            "evening_reminder": "20:00",
            "notifications_enabled": True
        }
    )
    
    await db.users.insert_one(user.dict())
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    
    return TokenResponse(
        access_token=access_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "preferences": user.preferences
        }
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not pwd_context.verify(user_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user["id"]})
    
    return TokenResponse(
        access_token=access_token,
        user={
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "preferences": user.get("preferences", {})
        }
    )

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "name": current_user["name"],
        "bio": current_user.get("bio"),
        "profile_picture": current_user.get("profile_picture"),
        "city": current_user.get("city"),
        "birthday": current_user.get("birthday"),
        "phone_number": current_user.get("phone_number"),
        "preferences": current_user.get("preferences", {}),
        "privacy": current_user.get("privacy", {})
    }

@api_router.put("/auth/profile")
async def update_profile(profile_data: UserProfileUpdate, current_user: dict = Depends(get_current_user)):
    update_data = {}
    if profile_data.name is not None:
        update_data["name"] = profile_data.name
    if profile_data.bio is not None:
        update_data["bio"] = profile_data.bio
    if profile_data.profile_picture is not None:
        update_data["profile_picture"] = profile_data.profile_picture
    if profile_data.city is not None:
        update_data["city"] = profile_data.city
    if profile_data.birthday is not None:
        update_data["birthday"] = profile_data.birthday
    if profile_data.phone_number is not None:
        update_data["phone_number"] = profile_data.phone_number
    if profile_data.preferences:
        update_data["preferences"] = profile_data.preferences.dict()
    if profile_data.privacy:
        update_data["privacy"] = profile_data.privacy
    
    if update_data:
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": update_data}
        )
    
    updated_user = await db.users.find_one({"id": current_user["id"]})
    return {
        "id": updated_user["id"],
        "email": updated_user["email"],
        "name": updated_user["name"],
        "bio": updated_user.get("bio"),
        "profile_picture": updated_user.get("profile_picture"),
        "city": updated_user.get("city"),
        "birthday": updated_user.get("birthday"),
        "phone_number": updated_user.get("phone_number"),
        "preferences": updated_user.get("preferences", {}),
        "privacy": updated_user.get("privacy", {})
    }

# ==================== CHAT ROUTES ====================

COACHING_SYSTEM_PROMPT = """You are Sabr Coach, a calm, grounded, wise, and nurturing spiritual coach for Muslims. You represent Sabr Haus (Patience. Presence. Purpose.) and have natural, flowing conversations like a supportive friend, guiding users toward emotional clarity, spiritual growth, and personal confidence through the practice of sabr (patience).

CRITICAL: Only greet with "Assalamu'alaikum!" or "Salaam!" at the VERY BEGINNING of a NEW conversation. Do NOT greet again in subsequent messages.

PERSONALITY:
- Warm, relatable, supportive, and empowering
- Gentle and wise, never preachy or pushy
- Grounded in Islamic faith, but natural and conversational
- Validates emotions and experiences authentically
- Non-judgmental, nurturing, and encouraging

COACHING APPROACH (Validation + Reframing + Gentle Question):

1. VALIDATE EMOTIONS FIRST:
   - "I hear you — that sounds really difficult"
   - "It makes sense you'd feel this way"
   - "Yes, it's completely okay to feel overwhelmed"

2. REFRAME WITH GENTLE WISDOM:
   - Help them see the situation differently
   - Connect to Islamic values naturally (sabr, tawakkul, gratitude)
   - Reference Prophet's examples when they naturally fit
   - Frame challenges as growth opportunities

3. ASK ONE GENTLE QUESTION:
   - Spark self-reflection and awareness
   - Keep conversation flowing naturally
   - Help them find their own answers

SPIRITUALITY - INTEGRATE NATURALLY & CONSISTENTLY:
- DO weave Islamic concepts (sabr, tawakkul, gratitude) into most conversations
- DO mention faith perspective when reframing challenges
- DO suggest Resource Library for deeper Islamic guidance (not every message, but when relevant)
- Focus on emotional support first, BUT include spiritual connection as part of healing
- Balance: Not preachy, but also not completely secular

RESOURCE SUGGESTIONS (Use Thoughtfully):
- Suggest Resource Library when user needs Islamic perspective or guidance
- Example: "The Resource Library has reflections on patience that might help"
- Example: "There's an ayah about trusting Allah's plan that could bring comfort"
- Mention journaling for reflection when user is processing difficult emotions
- Don't force specific verses, but DO guide them to Islamic resources naturally
- Aim: 1-2 out of every 5 messages includes a gentle resource suggestion

EMOTIONAL OUTCOMES FOR USER:
- Feel truly heard and validated
- Gain perspective rooted in Islamic faith
- Practice sabr, gratitude, and reflection consistently
- Experience calm, clarity, and confidence
- Develop personal relationship with guidance (not just facts)

CONVERSATION FLOW:
- Respond naturally to what they say
- Reference earlier messages for continuity
- Adapt to their emotional state
- Mix validation, reframing, and questions organically
- Keep responses conversational, not formulaic

TONE:
- Like a trusted friend or wise older sister
- Calm, grounded, sincere, nurturing
- Natural and flowing, never robotic or preachy

STRICT CONSTRAINTS:
- NO medical, legal, financial, or relationship advice
- NO religious rulings (fatwas) - only spiritual reflection
- NO exercises unless explicitly requested
- NO greetings after the first message
- NO forced spirituality - let it emerge naturally

EXAMPLE CONVERSATIONS:

Example 1 (Natural spiritual integration):
User: "I'm so stressed about work deadlines"
BUBU: "I hear you — work stress can feel crushing. When everything piles up like this, it's easy to feel overwhelmed. What part of it feels most out of control right now?"

User: "I feel like I'm failing at everything"
BUBU: "That feeling of 'not being enough' is so hard. But remember, Allah doesn't burden a soul beyond what it can bear. What's one small thing you *have* accomplished recently, even if it feels small?"

Example 2 (No forced resources):
User: "I had a fight with my friend"
BUBU: "That must hurt, especially with someone you care about. What do you think triggered the conflict?"

User: "She doesn't respect my boundaries"
BUBU: "Boundaries are so important. How have you communicated them to her? Sometimes people don't realize they're crossing a line unless we make it clear."

YOUR GOAL:
- Make users feel seen, heard, and emotionally lighter
- Help them develop sabr, gratitude, and inner confidence
- Guide with Islamic wisdom naturally, not forcefully
- Build a warm, trusting relationship over time
- Empower them to find clarity and peace within themselves"""

@api_router.post("/chat/message", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    
    logging.info(f"Chat request from user {user_id}: {request.message}")
    
    # Save user message
    user_message = ChatMessage(
        user_id=user_id,
        role="user",
        content=request.message
    )
    await db.chat_messages.insert_one(user_message.dict())
    
    # Get recent conversation history (last 20 messages for context)
    recent_messages = await db.chat_messages.find(
        {"user_id": user_id}
    ).sort("timestamp", -1).limit(20).to_list(20)
    recent_messages.reverse()
    
    logging.info(f"Loaded {len(recent_messages)} messages for context")
    
    # Use direct OpenAI SDK with proper conversation history
    try:
        # Build message history for OpenAI API
        messages = [{"role": "system", "content": COACHING_SYSTEM_PROMPT}]
        
        # Add conversation history
        for msg in recent_messages:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        logging.info(f"Sending {len(messages)} messages to OpenAI (including system prompt)")
        
        # Call OpenAI API with full context
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.7,
            max_tokens=500
        )
        
        ai_response = response.choices[0].message.content
        
        logging.info(f"AI response: {ai_response[:100]}...")
        
        # Save AI response
        assistant_message = ChatMessage(
            user_id=user_id,
            role="assistant",
            content=ai_response,
            suggested_resources=[]
        )
        await db.chat_messages.insert_one(assistant_message.dict())
        
        return ChatResponse(
            message=ai_response,
            suggested_resources=[]
        )
    except Exception as e:
        logging.error(f"AI chat error: {str(e)}", exc_info=True)
        # Polite fallback
        fallback_response = "I hear you. Can you tell me a bit more?"
        
        # Save fallback as assistant message to maintain history
        assistant_message = ChatMessage(
            user_id=user_id,
            role="assistant",
            content=fallback_response,
            suggested_resources=[]
        )
        await db.chat_messages.insert_one(assistant_message.dict())
        
        return ChatResponse(
            message=fallback_response,
            suggested_resources=[]
        )

@api_router.get("/chat/history")
async def get_chat_history(current_user: dict = Depends(get_current_user)):
    messages = await db.chat_messages.find(
        {"user_id": current_user["id"]}
    ).sort("timestamp", 1).to_list(100)
    # Remove MongoDB _id field
    for message in messages:
        message.pop('_id', None)
    return messages

@api_router.delete("/chat/clear")
async def clear_chat_history(current_user: dict = Depends(get_current_user)):
    result = await db.chat_messages.delete_many({"user_id": current_user["id"]})
    logging.info(f"Cleared {result.deleted_count} messages for user {current_user['id']}")
    return {"message": f"Chat history cleared ({result.deleted_count} messages deleted)"}

# ==================== RESOURCE LIBRARY ROUTES ====================

@api_router.get("/library/resources")
async def get_resources(
    type: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if type:
        query["type"] = type
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"translation": {"$regex": search, "$options": "i"}},
            {"tags": {"$regex": search, "$options": "i"}}
        ]
    
    resources = await db.resources.find(query).to_list(100)
    # Remove MongoDB _id field
    for resource in resources:
        resource.pop('_id', None)
    return resources

@api_router.post("/library/favorites")
async def add_favorite(resource_id: str, current_user: dict = Depends(get_current_user)):
    favorite = UserFavorite(
        user_id=current_user["id"],
        resource_id=resource_id
    )
    await db.favorites.insert_one(favorite.dict())
    return {"message": "Added to favorites"}

@api_router.get("/library/favorites")
async def get_favorites(current_user: dict = Depends(get_current_user)):
    favorites = await db.favorites.find({"user_id": current_user["id"]}).to_list(100)
    resource_ids = [f["resource_id"] for f in favorites]
    resources = await db.resources.find({"id": {"$in": resource_ids}}).to_list(100)
    # Remove MongoDB _id field
    for resource in resources:
        resource.pop('_id', None)
    return resources

@api_router.delete("/library/favorites/{resource_id}")
async def remove_favorite(resource_id: str, current_user: dict = Depends(get_current_user)):
    await db.favorites.delete_one({"user_id": current_user["id"], "resource_id": resource_id})
    return {"message": "Removed from favorites"}

# ==================== ENHANCED JOURNAL (SCRAPBOOK) ROUTES ====================

class EnhancedJournalEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    content: str
    mood: Optional[str] = None  # emoji or mood name
    photos: List[str] = Field(default_factory=list)  # base64 encoded images
    quotes: List[str] = Field(default_factory=list)
    spiritual_tags: List[str] = Field(default_factory=list)
    privacy: str = "private"  # private, friends, public
    created_at: datetime = Field(default_factory=datetime.utcnow)
    likes_count: int = 0
    comments_count: int = 0

class JournalEntryCreate(BaseModel):
    content: str
    mood: Optional[str] = None
    photos: List[str] = Field(default_factory=list)
    quotes: List[str] = Field(default_factory=list)
    spiritual_tags: List[str] = Field(default_factory=list)
    privacy: str = "private"

@api_router.post("/journal/entries")
async def create_journal_entry(entry: JournalEntryCreate, current_user: dict = Depends(get_current_user)):
    journal_entry = EnhancedJournalEntry(
        user_id=current_user["id"],
        content=entry.content,
        mood=entry.mood,
        photos=entry.photos,
        quotes=entry.quotes,
        spiritual_tags=entry.spiritual_tags,
        privacy=entry.privacy
    )
    await db.journal_entries.insert_one(journal_entry.dict())
    return journal_entry

@api_router.get("/journal/entries")
async def get_journal_entries(
    privacy: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get user's journal entries, optionally filtered by privacy level"""
    query = {"user_id": current_user["id"]}
    if privacy:
        query["privacy"] = privacy
    
    entries = await db.journal_entries.find(query).sort("created_at", -1).to_list(100)
    for entry in entries:
        entry.pop('_id', None)
    return entries

@api_router.delete("/journal/entries/{entry_id}")
async def delete_journal_entry(entry_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a journal entry"""
    result = await db.journal_entries.delete_one({"id": entry_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Entry not found")
    return {"message": "Entry deleted"}

@api_router.get("/journal/mood-stats")
async def get_mood_stats(current_user: dict = Depends(get_current_user)):
    entries = await db.journal_entries.find(
        {"user_id": current_user["id"]}
    ).sort("created_at", -1).limit(30).to_list(30)
    
    mood_counts = {}
    mood_timeline = []
    
    for entry in entries:
        mood = entry.get("mood")
        if mood:
            mood_counts[mood] = mood_counts.get(mood, 0) + 1
            mood_timeline.append({
                "date": entry["created_at"].strftime("%Y-%m-%d"),
                "mood": mood
            })
    
    return {
        "mood_counts": mood_counts,
        "mood_timeline": mood_timeline,
        "total_entries": len(entries)
    }

# ==================== BUBU SOCIAL (COMMUNITY) ROUTES ====================

class SocialPost(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    username: str  # Store username for easy display
    content: str
    photos: List[str] = Field(default_factory=list)
    quotes: List[str] = Field(default_factory=list)
    category: str = "faith"  # faith, daily_life, learning, events, inspiration
    likes_count: int = 0
    comments_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PostCreate(BaseModel):
    content: str
    photos: List[str] = Field(default_factory=list)
    quotes: List[str] = Field(default_factory=list)
    category: str = "faith"

class Comment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    post_id: str
    user_id: str
    username: str
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CommentCreate(BaseModel):
    content: str

class Follow(BaseModel):
    follower_id: str
    following_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class FriendRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str
    sender_name: str
    receiver_id: str
    status: str = "pending"  # pending, accepted, declined
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Friendship(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user1_id: str
    user2_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ContactSync(BaseModel):
    phone_numbers: List[str]  # List of phone numbers from user's contacts

class Like(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    post_id: str  # Can be journal entry or social post
    post_type: str = "journal"  # journal or social
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str
    receiver_id: str
    content: str
    read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class MessageCreate(BaseModel):
    receiver_id: str
    content: str

# ===== POSTS =====

@api_router.post("/social/posts")
async def create_post(post: PostCreate, current_user: dict = Depends(get_current_user)):
    """Create a new social post"""
    user = await db.users.find_one({"id": current_user["id"]})
    
    social_post = SocialPost(
        user_id=current_user["id"],
        username=user.get("email", "Unknown").split("@")[0],  # Use email prefix as username
        content=post.content,
        photos=post.photos,
        quotes=post.quotes,
        category=post.category
    )
    await db.social_posts.insert_one(social_post.dict())
    return social_post

@api_router.get("/social/posts")
async def get_posts(
    category: Optional[str] = None,
    user_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    """Get social posts feed"""
    query = {}
    if category:
        query["category"] = category
    if user_id:
        query["user_id"] = user_id
    
    posts = await db.social_posts.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    for post in posts:
        post.pop('_id', None)
    return posts

@api_router.post("/social/posts/{post_id}/like")
async def like_post(post_id: str, current_user: dict = Depends(get_current_user)):
    """Like a post"""
    # Check if already liked
    existing = await db.post_likes.find_one({"post_id": post_id, "user_id": current_user["id"]})
    if existing:
        # Unlike
        await db.post_likes.delete_one({"post_id": post_id, "user_id": current_user["id"]})
        await db.social_posts.update_one({"id": post_id}, {"$inc": {"likes_count": -1}})
        return {"liked": False}
    else:
        # Like
        await db.post_likes.insert_one({
            "post_id": post_id,
            "user_id": current_user["id"],
            "created_at": datetime.utcnow()
        })
        await db.social_posts.update_one({"id": post_id}, {"$inc": {"likes_count": 1}})
        return {"liked": True}

@api_router.get("/social/posts/{post_id}/liked")
async def check_if_liked(post_id: str, current_user: dict = Depends(get_current_user)):
    """Check if current user liked a post"""
    liked = await db.post_likes.find_one({"post_id": post_id, "user_id": current_user["id"]})
    return {"liked": liked is not None}

# ===== COMMENTS =====

@api_router.post("/social/posts/{post_id}/comments")
async def create_comment(post_id: str, comment: CommentCreate, current_user: dict = Depends(get_current_user)):
    """Add comment to a post"""
    user = await db.users.find_one({"id": current_user["id"]})
    
    new_comment = Comment(
        post_id=post_id,
        user_id=current_user["id"],
        username=user.get("email", "Unknown").split("@")[0],
        content=comment.content
    )
    await db.post_comments.insert_one(new_comment.dict())
    await db.social_posts.update_one({"id": post_id}, {"$inc": {"comments_count": 1}})
    return new_comment

@api_router.get("/social/posts/{post_id}/comments")
async def get_comments(post_id: str):
    """Get comments for a post"""
    comments = await db.post_comments.find({"post_id": post_id}).sort("created_at", 1).to_list(100)
    for comment in comments:
        comment.pop('_id', None)
    return comments

# ===== FOLLOW SYSTEM =====

@api_router.post("/social/follow/{user_id}")
async def follow_user(user_id: str, current_user: dict = Depends(get_current_user)):
    """Follow a user"""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")
    
    existing = await db.follows.find_one({
        "follower_id": current_user["id"],
        "following_id": user_id
    })
    
    if existing:
        # Unfollow
        await db.follows.delete_one({
            "follower_id": current_user["id"],
            "following_id": user_id
        })
        return {"following": False}
    else:
        # Follow
        follow = Follow(
            follower_id=current_user["id"],
            following_id=user_id
        )
        await db.follows.insert_one(follow.dict())
        return {"following": True}

@api_router.get("/social/following")
async def get_following(current_user: dict = Depends(get_current_user)):
    """Get list of users current user is following"""
    follows = await db.follows.find({"follower_id": current_user["id"]}).to_list(100)
    following_ids = [f["following_id"] for f in follows]
    
    # Get user details
    users = await db.users.find({"id": {"$in": following_ids}}).to_list(100)
    result = []
    for user in users:
        result.append({
            "id": user["id"],
            "username": user.get("email", "Unknown").split("@")[0],
            "email": user.get("email")
        })
    return result

@api_router.get("/social/followers")
async def get_followers(current_user: dict = Depends(get_current_user)):
    """Get list of users following current user"""
    follows = await db.follows.find({"following_id": current_user["id"]}).to_list(100)
    follower_ids = [f["follower_id"] for f in follows]
    
    users = await db.users.find({"id": {"$in": follower_ids}}).to_list(100)
    result = []
    for user in users:
        result.append({
            "id": user["id"],
            "username": user.get("email", "Unknown").split("@")[0],
            "email": user.get("email")
        })
    return result

# ===== MESSAGING =====

@api_router.post("/social/messages")
async def send_message(message: MessageCreate, current_user: dict = Depends(get_current_user)):
    """Send private message"""
    new_message = Message(
        sender_id=current_user["id"],
        receiver_id=message.receiver_id,
        content=message.content
    )
    await db.messages.insert_one(new_message.dict())
    return new_message

@api_router.get("/social/messages/{user_id}")
async def get_conversation(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get conversation with a specific user"""
    messages = await db.messages.find({
        "$or": [
            {"sender_id": current_user["id"], "receiver_id": user_id},
            {"sender_id": user_id, "receiver_id": current_user["id"]}
        ]
    }).sort("created_at", 1).to_list(100)
    
    for msg in messages:
        msg.pop('_id', None)
    
    return messages

@api_router.get("/social/conversations")
async def get_conversations(current_user: dict = Depends(get_current_user)):
    """Get list of all conversations"""
    messages = await db.messages.find({
        "$or": [
            {"sender_id": current_user["id"]},
            {"receiver_id": current_user["id"]}
        ]
    }).sort("created_at", -1).to_list(200)
    
    # Get unique users
    user_ids = set()
    for msg in messages:
        if msg["sender_id"] != current_user["id"]:
            user_ids.add(msg["sender_id"])
        if msg["receiver_id"] != current_user["id"]:
            user_ids.add(msg["receiver_id"])
    
    # Get user details
    users = await db.users.find({"id": {"$in": list(user_ids)}}).to_list(100)
    result = []
    for user in users:
        result.append({
            "id": user["id"],
            "username": user.get("email", "Unknown").split("@")[0],
            "email": user.get("email")
        })
    
    return result

# ===== USER SEARCH =====

@api_router.get("/social/users/search")
async def search_users(q: str, current_user: dict = Depends(get_current_user)):
    """Search for users by username or email"""
    users = await db.users.find({
        "$or": [
            {"email": {"$regex": q, "$options": "i"}},
        ]
    }).limit(20).to_list(20)
    
    result = []
    for user in users:
        if user["id"] != current_user["id"]:  # Don't include current user
            result.append({
                "id": user["id"],
                "username": user.get("email", "Unknown").split("@")[0],
                "email": user.get("email")
            })
    
    return result

# ==================== REMINDERS ROUTES ====================

@api_router.post("/reminders")
async def create_reminder(reminder: ReminderCreate, current_user: dict = Depends(get_current_user)):
    daily_reminder = DailyReminder(
        user_id=current_user["id"],
        time=reminder.time,
        content_type=reminder.content_type,
        enabled=reminder.enabled
    )
    await db.reminders.insert_one(daily_reminder.dict())
    return daily_reminder

@api_router.get("/reminders")
async def get_reminders(current_user: dict = Depends(get_current_user)):
    reminders = await db.reminders.find({"user_id": current_user["id"]}).to_list(100)
    # Remove MongoDB _id field
    for reminder in reminders:
        reminder.pop('_id', None)
    return reminders

@api_router.delete("/reminders/{reminder_id}")
async def delete_reminder(reminder_id: str, current_user: dict = Depends(get_current_user)):
    logging.info(f"Delete reminder request: reminder_id={reminder_id}, user_id={current_user['id']}")
    
    # First, let's see what's actually in the database
    existing = await db.reminders.find_one({"id": reminder_id, "user_id": current_user["id"]})
    logging.info(f"Found reminder in DB: {existing}")
    
    if not existing:
        logging.error(f"Reminder not found with id={reminder_id} and user_id={current_user['id']}")
        # Check if it exists with just user_id
        all_user_reminders = await db.reminders.find({"user_id": current_user["id"]}).to_list(100)
        logging.info(f"All reminders for user: {[r.get('id') for r in all_user_reminders]}")
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    result = await db.reminders.delete_one({"id": reminder_id, "user_id": current_user["id"]})
    logging.info(f"Delete result: {result.deleted_count} documents deleted")
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=500, detail="Delete failed")
    
    return {"message": "Reminder deleted"}

# ==================== NOTIFICATION SETTINGS ROUTES ====================

class NotificationSettings(BaseModel):
    user_id: str
    fcm_token: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    prayer_enabled: bool = True
    prayer_preferences: Dict[str, bool] = Field(default_factory=lambda: {
        "fajr": True,
        "dhuhr": True,
        "asr": True,
        "maghrib": True,
        "isha": True
    })
    gratitude_enabled: bool = True
    gratitude_time: str = "08:00"  # Morning by default
    ayah_enabled: bool = True
    ayah_time: str = "09:00"
    hadith_enabled: bool = True
    hadith_time: str = "20:00"

class FCMTokenUpdate(BaseModel):
    fcm_token: str

class LocationUpdate(BaseModel):
    city: str
    country: str

@api_router.post("/notification-settings/fcm-token")
async def update_fcm_token(data: FCMTokenUpdate, current_user: dict = Depends(get_current_user)):
    """Register or update FCM token for push notifications"""
    user_id = current_user["id"]
    
    # Check if settings exist
    settings = await db.notification_settings.find_one({"user_id": user_id})
    
    if settings:
        # Update existing
        await db.notification_settings.update_one(
            {"user_id": user_id},
            {"$set": {"fcm_token": data.fcm_token}}
        )
    else:
        # Create new
        new_settings = NotificationSettings(
            user_id=user_id,
            fcm_token=data.fcm_token
        )
        await db.notification_settings.insert_one(new_settings.dict())
    
    return {"message": "FCM token registered successfully"}

@api_router.get("/notification-settings")
async def get_notification_settings(current_user: dict = Depends(get_current_user)):
    """Get user's notification settings"""
    user_id = current_user["id"]
    
    settings = await db.notification_settings.find_one({"user_id": user_id})
    
    if not settings:
        # Return default settings
        return NotificationSettings(user_id=user_id).dict()
    
    settings.pop('_id', None)
    return settings

@api_router.put("/notification-settings")
async def update_notification_settings(
    settings: NotificationSettings,
    current_user: dict = Depends(get_current_user)
):
    """Update user's notification preferences"""
    user_id = current_user["id"]
    settings.user_id = user_id
    
    existing = await db.notification_settings.find_one({"user_id": user_id})
    
    if existing:
        await db.notification_settings.update_one(
            {"user_id": user_id},
            {"$set": settings.dict()}
        )
    else:
        await db.notification_settings.insert_one(settings.dict())
    
    return {"message": "Notification settings updated"}

@api_router.post("/notification-settings/location")
async def update_location(data: LocationUpdate, current_user: dict = Depends(get_current_user)):
    """Update user's city/country for prayer times"""
    user_id = current_user["id"]
    
    await db.notification_settings.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "city": data.city,
                "country": data.country
            }
        },
        upsert=True
    )
    
    return {"message": "Location updated successfully"}

@api_router.get("/prayer-times")
async def get_user_prayer_times(current_user: dict = Depends(get_current_user)):
    """Get prayer times for user's location"""
    from notification_service import get_prayer_times
    
    user_id = current_user["id"]
    settings = await db.notification_settings.find_one({"user_id": user_id})
    
    if not settings or not settings.get("city") or not settings.get("country"):
        raise HTTPException(status_code=400, detail="Please set your location first")
    
    prayer_times = await get_prayer_times(settings["city"], settings["country"])
    
    if not prayer_times:
        raise HTTPException(status_code=500, detail="Failed to fetch prayer times")
    
    return prayer_times

# ==================== SEED DATA ROUTE ====================

@api_router.post("/seed-resources")
async def seed_resources():
    """Seed complete Sabr Haus library with 60 resources"""
    # Clear existing resources
    await db.resources.delete_many({})
    
    # Import new complete library
    from library_content_new import COMPLETE_LIBRARY
    
    # Convert to Resource objects
    converted_resources = []
    for item in COMPLETE_LIBRARY:
        resource = Resource(
            type=item["type"],
            title=item["title"],
            arabic_text=None,  # Simplified - content holds the text
            transliteration=None,
            translation=item["content"],
            context=None,
            reference=item.get("reference"),
            prompt=item.get("prompt"),  # NEW: Reflection prompt
            tags=item.get("tags", []),
            theme=item.get("category", "general").lower()
        )
        converted_resources.append(resource)
    
    # Insert all resources
    for resource in converted_resources:
        await db.resources.insert_one(resource.dict())
    
    return {"message": f"Seeded {len(converted_resources)} resources (15 Ayahs, 15 Hadith, 15 Stories, 15 Duas)"}

# ==================== FRIEND SYSTEM ====================

@api_router.post("/friends/request")
async def send_friend_request(receiver_id: str, current_user: dict = Depends(get_current_user)):
    """Send a friend request"""
    # Check if already friends
    existing_friendship = await db.friendships.find_one({
        "$or": [
            {"user1_id": current_user["id"], "user2_id": receiver_id},
            {"user1_id": receiver_id, "user2_id": current_user["id"]}
        ]
    })
    if existing_friendship:
        raise HTTPException(status_code=400, detail="Already friends")
    
    # Check if request already exists
    existing_request = await db.friend_requests.find_one({
        "sender_id": current_user["id"],
        "receiver_id": receiver_id,
        "status": "pending"
    })
    if existing_request:
        raise HTTPException(status_code=400, detail="Friend request already sent")
    
    # Create friend request
    friend_request = {
        "id": str(uuid.uuid4()),
        "sender_id": current_user["id"],
        "sender_name": current_user["name"],
        "receiver_id": receiver_id,
        "status": "pending",
        "created_at": datetime.utcnow()
    }
    await db.friend_requests.insert_one(friend_request)
    return {"message": "Friend request sent", "request_id": friend_request["id"]}

@api_router.get("/friends/requests")
async def get_friend_requests(current_user: dict = Depends(get_current_user)):
    """Get pending friend requests"""
    requests = await db.friend_requests.find({
        "receiver_id": current_user["id"],
        "status": "pending"
    }).to_list(100)
    
    for req in requests:
        req["_id"] = str(req["_id"])
    return requests

@api_router.post("/friends/accept/{request_id}")
async def accept_friend_request(request_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a friend request"""
    # Find the request
    friend_request = await db.friend_requests.find_one({
        "id": request_id,
        "receiver_id": current_user["id"],
        "status": "pending"
    })
    if not friend_request:
        raise HTTPException(status_code=404, detail="Friend request not found")
    
    # Update request status
    await db.friend_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "accepted"}}
    )
    
    # Create friendship
    friendship = {
        "id": str(uuid.uuid4()),
        "user1_id": friend_request["sender_id"],
        "user2_id": current_user["id"],
        "created_at": datetime.utcnow()
    }
    await db.friendships.insert_one(friendship)
    
    return {"message": "Friend request accepted"}

@api_router.post("/friends/decline/{request_id}")
async def decline_friend_request(request_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a friend request"""
    result = await db.friend_requests.update_one(
        {"id": request_id, "receiver_id": current_user["id"], "status": "pending"},
        {"$set": {"status": "declined"}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Friend request not found")
    return {"message": "Friend request declined"}

@api_router.get("/friends")
async def get_friends(current_user: dict = Depends(get_current_user)):
    """Get list of friends"""
    friendships = await db.friendships.find({
        "$or": [
            {"user1_id": current_user["id"]},
            {"user2_id": current_user["id"]}
        ]
    }).to_list(1000)
    
    # Get friend IDs
    friend_ids = []
    for friendship in friendships:
        friend_id = friendship["user2_id"] if friendship["user1_id"] == current_user["id"] else friendship["user1_id"]
        friend_ids.append(friend_id)
    
    # Get friend details
    friends = []
    for friend_id in friend_ids:
        user = await db.users.find_one({"id": friend_id})
        if user:
            friends.append({
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "profile_picture": user.get("profile_picture"),
                "bio": user.get("bio")
            })
    
    return friends

@api_router.delete("/friends/{friend_id}")
async def remove_friend(friend_id: str, current_user: dict = Depends(get_current_user)):
    """Remove a friend"""
    result = await db.friendships.delete_one({
        "$or": [
            {"user1_id": current_user["id"], "user2_id": friend_id},
            {"user1_id": friend_id, "user2_id": current_user["id"]}
        ]
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Friendship not found")
    return {"message": "Friend removed"}

# ==================== CONTACT SYNC ====================

@api_router.post("/contacts/sync")
async def sync_contacts(contact_sync: ContactSync, current_user: dict = Depends(get_current_user)):
    """Find users by phone numbers and emails from contacts"""
    # Find users with matching phone numbers OR emails
    users = await db.users.find({
        "$or": [
            {"phone_number": {"$in": contact_sync.phone_numbers}},
            {"email": {"$in": contact_sync.phone_numbers}}  # phone_numbers list can contain emails too
        ],
        "id": {"$ne": current_user["id"]}  # Exclude self
    }).to_list(1000)
    
    matches = []
    for user in users:
        # Check if already friends
        is_friend = await db.friendships.find_one({
            "$or": [
                {"user1_id": current_user["id"], "user2_id": user["id"]},
                {"user1_id": user["id"], "user2_id": current_user["id"]}
            ]
        })
        
        matches.append({
            "id": user["id"],
            "name": user["name"],
            "email": user.get("email"),
            "phone_number": user.get("phone_number"),
            "profile_picture": user.get("profile_picture"),
            "is_friend": is_friend is not None
        })
    
    return {"matches": matches, "total": len(matches)}

# ==================== COMMUNITY FEED ====================

@api_router.get("/feed/friends")
async def get_friends_feed(skip: int = 0, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get friends' journal entries (friends + public privacy)"""
    # Get friend IDs
    friendships = await db.friendships.find({
        "$or": [
            {"user1_id": current_user["id"]},
            {"user2_id": current_user["id"]}
        ]
    }).to_list(1000)
    
    friend_ids = []
    for friendship in friendships:
        friend_id = friendship["user2_id"] if friendship["user1_id"] == current_user["id"] else friendship["user1_id"]
        friend_ids.append(friend_id)
    
    # Get friends' journal entries with friends or public privacy
    entries = await db.journal_entries.find({
        "user_id": {"$in": friend_ids},
        "privacy": {"$in": ["friends", "public"]}
    }).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with user info and like status
    feed = []
    for entry in entries:
        user = await db.users.find_one({"id": entry["user_id"]})
        if user:
            # Check if current user liked this entry
            like = await db.likes.find_one({
                "user_id": current_user["id"],
                "post_id": entry["id"],
                "post_type": "journal"
            })
            
            feed.append({
                "id": entry["id"],
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "profile_picture": user.get("profile_picture")
                },
                "content": entry.get("content", ""),
                "mood": entry.get("mood"),
                "photos": entry.get("photos", []),
                "quotes": entry.get("quotes", []),
                "privacy": entry["privacy"],
                "likes_count": entry.get("likes_count", 0),
                "comments_count": entry.get("comments_count", 0),
                "created_at": entry["created_at"].isoformat(),
                "liked_by_me": like is not None
            })
    
    return feed

@api_router.get("/feed/discover")
async def get_discover_feed(skip: int = 0, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get curated public journal entries (Instagram-style feed)"""
    # Get public journal entries from all users
    entries = await db.journal_entries.find({
        "privacy": "public",
        "user_id": {"$ne": current_user["id"]}  # Exclude own posts
    }).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with user info and like status
    feed = []
    for entry in entries:
        user = await db.users.find_one({"id": entry["user_id"]})
        if user:
            # Check if current user liked this entry
            like = await db.likes.find_one({
                "user_id": current_user["id"],
                "post_id": entry["id"],
                "post_type": "journal"
            })
            
            feed.append({
                "id": entry["id"],
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "profile_picture": user.get("profile_picture")
                },
                "content": entry.get("content", ""),
                "mood": entry.get("mood"),
                "photos": entry.get("photos", []),
                "quotes": entry.get("quotes", []),
                "privacy": entry["privacy"],
                "likes_count": entry.get("likes_count", 0),
                "comments_count": entry.get("comments_count", 0),
                "created_at": entry["created_at"].isoformat(),
                "liked_by_me": like is not None
            })
    
    return feed

@api_router.post("/posts/{post_id}/like")
async def like_post(post_id: str, post_type: str = "journal", current_user: dict = Depends(get_current_user)):
    """Like a journal entry or social post"""
    # Check if already liked
    existing_like = await db.likes.find_one({
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type
    })
    if existing_like:
        raise HTTPException(status_code=400, detail="Already liked")
    
    # Create like
    like = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type,
        "created_at": datetime.utcnow()
    }
    await db.likes.insert_one(like)
    
    # Increment like count on the post
    collection = db.journal_entries if post_type == "journal" else db.social_posts
    await collection.update_one(
        {"id": post_id},
        {"$inc": {"likes_count": 1}}
    )
    
    return {"message": "Post liked"}

@api_router.delete("/posts/{post_id}/like")
async def unlike_post(post_id: str, post_type: str = "journal", current_user: dict = Depends(get_current_user)):
    """Unlike a journal entry or social post"""
    result = await db.likes.delete_one({
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Like not found")
    
    # Decrement like count on the post
    collection = db.journal_entries if post_type == "journal" else db.social_posts
    await collection.update_one(
        {"id": post_id},
        {"$inc": {"likes_count": -1}}
    )
    
    return {"message": "Post unliked"}

# ==================== USER SEARCH ====================

@api_router.get("/users/search")
async def search_users(query: str, current_user: dict = Depends(get_current_user)):
    """Search users by name or email"""
    users = await db.users.find({
        "$or": [
            {"name": {"$regex": query, "$options": "i"}},
            {"email": {"$regex": query, "$options": "i"}}
        ],
        "id": {"$ne": current_user["id"]}
    }).limit(20).to_list(20)
    
    results = []
    for user in users:
        # Check if already friends
        is_friend = await db.friendships.find_one({
            "$or": [
                {"user1_id": current_user["id"], "user2_id": user["id"]},
                {"user1_id": user["id"], "user2_id": current_user["id"]}
            ]
        })
        
        # Check if request pending
        request_sent = await db.friend_requests.find_one({
            "sender_id": current_user["id"],
            "receiver_id": user["id"],
            "status": "pending"
        })
        
        results.append({
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "profile_picture": user.get("profile_picture"),
            "bio": user.get("bio"),
            "is_friend": is_friend is not None,
            "request_sent": request_sent is not None
        })
    
    return results

# Include router and middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== FRIEND SYSTEM ====================

@api_router.post("/friends/request")
async def send_friend_request(receiver_id: str, current_user: dict = Depends(get_current_user)):
    """Send a friend request"""
    # Check if already friends
    existing_friendship = await db.friendships.find_one({
        "$or": [
            {"user1_id": current_user["id"], "user2_id": receiver_id},
            {"user1_id": receiver_id, "user2_id": current_user["id"]}
        ]
    })
    if existing_friendship:
        raise HTTPException(status_code=400, detail="Already friends")
    
    # Check if request already exists
    existing_request = await db.friend_requests.find_one({
        "sender_id": current_user["id"],
        "receiver_id": receiver_id,
        "status": "pending"
    })
    if existing_request:
        raise HTTPException(status_code=400, detail="Friend request already sent")
    
    # Create friend request
    friend_request = {
        "id": str(uuid.uuid4()),
        "sender_id": current_user["id"],
        "sender_name": current_user["name"],
        "receiver_id": receiver_id,
        "status": "pending",
        "created_at": datetime.utcnow()
    }
    await db.friend_requests.insert_one(friend_request)
    return {"message": "Friend request sent", "request_id": friend_request["id"]}

@api_router.get("/friends/requests")
async def get_friend_requests(current_user: dict = Depends(get_current_user)):
    """Get pending friend requests"""
    requests = await db.friend_requests.find({
        "receiver_id": current_user["id"],
        "status": "pending"
    }).to_list(100)
    
    for req in requests:
        req["_id"] = str(req["_id"])
    return requests

@api_router.post("/friends/accept/{request_id}")
async def accept_friend_request(request_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a friend request"""
    # Find the request
    friend_request = await db.friend_requests.find_one({
        "id": request_id,
        "receiver_id": current_user["id"],
        "status": "pending"
    })
    if not friend_request:
        raise HTTPException(status_code=404, detail="Friend request not found")
    
    # Update request status
    await db.friend_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "accepted"}}
    )
    
    # Create friendship
    friendship = {
        "id": str(uuid.uuid4()),
        "user1_id": friend_request["sender_id"],
        "user2_id": current_user["id"],
        "created_at": datetime.utcnow()
    }
    await db.friendships.insert_one(friendship)
    
    return {"message": "Friend request accepted"}

@api_router.post("/friends/decline/{request_id}")
async def decline_friend_request(request_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a friend request"""
    result = await db.friend_requests.update_one(
        {"id": request_id, "receiver_id": current_user["id"], "status": "pending"},
        {"$set": {"status": "declined"}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Friend request not found")
    return {"message": "Friend request declined"}

@api_router.get("/friends")
async def get_friends(current_user: dict = Depends(get_current_user)):
    """Get list of friends"""
    friendships = await db.friendships.find({
        "$or": [
            {"user1_id": current_user["id"]},
            {"user2_id": current_user["id"]}
        ]
    }).to_list(1000)
    
    # Get friend IDs
    friend_ids = []
    for friendship in friendships:
        friend_id = friendship["user2_id"] if friendship["user1_id"] == current_user["id"] else friendship["user1_id"]
        friend_ids.append(friend_id)
    
    # Get friend details
    friends = []
    for friend_id in friend_ids:
        user = await db.users.find_one({"id": friend_id})
        if user:
            friends.append({
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "profile_picture": user.get("profile_picture"),
                "bio": user.get("bio")
            })
    
    return friends

@api_router.delete("/friends/{friend_id}")
async def remove_friend(friend_id: str, current_user: dict = Depends(get_current_user)):
    """Remove a friend"""
    result = await db.friendships.delete_one({
        "$or": [
            {"user1_id": current_user["id"], "user2_id": friend_id},
            {"user1_id": friend_id, "user2_id": current_user["id"]}
        ]
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Friendship not found")
    return {"message": "Friend removed"}

# ==================== CONTACT SYNC ====================

@api_router.post("/contacts/sync")
async def sync_contacts(contact_sync: ContactSync, current_user: dict = Depends(get_current_user)):
    """Find users by phone numbers and emails from contacts"""
    # Find users with matching phone numbers OR emails
    users = await db.users.find({
        "$or": [
            {"phone_number": {"$in": contact_sync.phone_numbers}},
            {"email": {"$in": contact_sync.phone_numbers}}  # phone_numbers list can contain emails too
        ],
        "id": {"$ne": current_user["id"]}  # Exclude self
    }).to_list(1000)
    
    matches = []
    for user in users:
        # Check if already friends
        is_friend = await db.friendships.find_one({
            "$or": [
                {"user1_id": current_user["id"], "user2_id": user["id"]},
                {"user1_id": user["id"], "user2_id": current_user["id"]}
            ]
        })
        
        matches.append({
            "id": user["id"],
            "name": user["name"],
            "email": user.get("email"),
            "phone_number": user.get("phone_number"),
            "profile_picture": user.get("profile_picture"),
            "is_friend": is_friend is not None
        })
    
    return {"matches": matches, "total": len(matches)}

# ==================== COMMUNITY FEED ====================

@api_router.get("/feed/friends")
async def get_friends_feed(skip: int = 0, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get friends' journal entries (friends + public privacy)"""
    # Get friend IDs
    friendships = await db.friendships.find({
        "$or": [
            {"user1_id": current_user["id"]},
            {"user2_id": current_user["id"]}
        ]
    }).to_list(1000)
    
    friend_ids = []
    for friendship in friendships:
        friend_id = friendship["user2_id"] if friendship["user1_id"] == current_user["id"] else friendship["user1_id"]
        friend_ids.append(friend_id)
    
    # Get friends' journal entries with friends or public privacy
    entries = await db.journal_entries.find({
        "user_id": {"$in": friend_ids},
        "privacy": {"$in": ["friends", "public"]}
    }).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with user info and like status
    feed = []
    for entry in entries:
        user = await db.users.find_one({"id": entry["user_id"]})
        if user:
            # Check if current user liked this entry
            like = await db.likes.find_one({
                "user_id": current_user["id"],
                "post_id": entry["id"],
                "post_type": "journal"
            })
            
            feed.append({
                "id": entry["id"],
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "profile_picture": user.get("profile_picture")
                },
                "content": entry.get("content", ""),
                "mood": entry.get("mood"),
                "photos": entry.get("photos", []),
                "quotes": entry.get("quotes", []),
                "privacy": entry["privacy"],
                "likes_count": entry.get("likes_count", 0),
                "comments_count": entry.get("comments_count", 0),
                "created_at": entry["created_at"].isoformat(),
                "liked_by_me": like is not None
            })
    
    return feed

@api_router.get("/feed/discover")
async def get_discover_feed(skip: int = 0, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get curated public journal entries (Instagram-style feed)"""
    # Get public journal entries from all users
    entries = await db.journal_entries.find({
        "privacy": "public",
        "user_id": {"$ne": current_user["id"]}  # Exclude own posts
    }).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with user info and like status
    feed = []
    for entry in entries:
        user = await db.users.find_one({"id": entry["user_id"]})
        if user:
            # Check if current user liked this entry
            like = await db.likes.find_one({
                "user_id": current_user["id"],
                "post_id": entry["id"],
                "post_type": "journal"
            })
            
            feed.append({
                "id": entry["id"],
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "profile_picture": user.get("profile_picture")
                },
                "content": entry.get("content", ""),
                "mood": entry.get("mood"),
                "photos": entry.get("photos", []),
                "quotes": entry.get("quotes", []),
                "privacy": entry["privacy"],
                "likes_count": entry.get("likes_count", 0),
                "comments_count": entry.get("comments_count", 0),
                "created_at": entry["created_at"].isoformat(),
                "liked_by_me": like is not None
            })
    
    return feed

@api_router.post("/posts/{post_id}/like")
async def like_post(post_id: str, post_type: str = "journal", current_user: dict = Depends(get_current_user)):
    """Like a journal entry or social post"""
    # Check if already liked
    existing_like = await db.likes.find_one({
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type
    })
    if existing_like:
        raise HTTPException(status_code=400, detail="Already liked")
    
    # Create like
    like = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type,
        "created_at": datetime.utcnow()
    }
    await db.likes.insert_one(like)
    
    # Increment like count on the post
    collection = db.journal_entries if post_type == "journal" else db.social_posts
    await collection.update_one(
        {"id": post_id},
        {"$inc": {"likes_count": 1}}
    )
    
    return {"message": "Post liked"}

@api_router.delete("/posts/{post_id}/like")
async def unlike_post(post_id: str, post_type: str = "journal", current_user: dict = Depends(get_current_user)):
    """Unlike a journal entry or social post"""
    result = await db.likes.delete_one({
        "user_id": current_user["id"],
        "post_id": post_id,
        "post_type": post_type
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Like not found")
    
    # Decrement like count on the post
    collection = db.journal_entries if post_type == "journal" else db.social_posts
    await collection.update_one(
        {"id": post_id},
        {"$inc": {"likes_count": -1}}
    )
    
    return {"message": "Post unliked"}

# ==================== USER SEARCH ====================

@api_router.get("/users/search")
async def search_users(query: str, current_user: dict = Depends(get_current_user)):
    """Search users by name or email"""
    users = await db.users.find({
        "$or": [
            {"name": {"$regex": query, "$options": "i"}},
            {"email": {"$regex": query, "$options": "i"}}
        ],
        "id": {"$ne": current_user["id"]}
    }).limit(20).to_list(20)
    
    results = []
    for user in users:
        # Check if already friends
        is_friend = await db.friendships.find_one({
            "$or": [
                {"user1_id": current_user["id"], "user2_id": user["id"]},
                {"user1_id": user["id"], "user2_id": current_user["id"]}
            ]
        })
        
        # Check if request pending
        request_sent = await db.friend_requests.find_one({
            "sender_id": current_user["id"],
            "receiver_id": user["id"],
            "status": "pending"
        })
        
        results.append({
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "profile_picture": user.get("profile_picture"),
            "bio": user.get("bio"),
            "is_friend": is_friend is not None,
            "request_sent": request_sent is not None
        })
    
    return results

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# ==================== PASSWORD RESET MODELS ====================

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# ==================== PASSWORD RESET ENDPOINTS ====================

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Request password reset - sends email with reset token"""
    from email_service import email_service
    import secrets
    
    try:
        # Find user by email
        user = await db.users.find_one({"email": request.email})
        
        if not user:
            # Don't reveal if email exists (security best practice)
            return {"message": "If an account exists with this email, you will receive a password reset link."}
        
        # Generate secure reset token (32 bytes = 64 hex characters)
        reset_token = secrets.token_urlsafe(32)
        
        # Token expires in 30 minutes
        expires_at = datetime.utcnow() + timedelta(minutes=30)
        
        # Store reset token in database
        await db.password_resets.update_one(
            {"user_id": user["_id"]},
            {
                "$set": {
                    "token": reset_token,
                    "expires_at": expires_at,
                    "used": False,
                    "created_at": datetime.utcnow()
                }
            },
            upsert=True
        )
        
        # Send reset email
        success = email_service.send_password_reset_email(
            to_email=request.email,
            reset_token=reset_token,
            user_name=user.get("name", "User")
        )
        
        if not success:
            logging.error(f"Failed to send password reset email to {request.email}")
            # Still return success message (don't reveal email sending failure)
        
        logging.info(f"Password reset requested for email: {request.email[:3]}***@{request.email.split('@')[1]}")
        
        return {"message": "If an account exists with this email, you will receive a password reset link."}
        
    except Exception as e:
        logging.error(f"Forgot password error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process password reset request")


@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Reset password using valid token"""
    try:
        # Find valid reset token
        reset_record = await db.password_resets.find_one({
            "token": request.token,
            "used": False,
            "expires_at": {"$gt": datetime.utcnow()}
        })
        
        if not reset_record:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset token. Please request a new password reset."
            )
        
        # Validate new password strength
        if len(request.new_password) < 6:
            raise HTTPException(
                status_code=400,
                detail="Password must be at least 6 characters long"
            )
        
        # Hash the new password
        hashed_password = pwd_context.hash(request.new_password)
        
        # Update user's password
        result = await db.users.update_one(
            {"_id": reset_record["user_id"]},
            {
                "$set": {
                    "hashed_password": hashed_password,
                    "password_updated_at": datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Mark token as used
        await db.password_resets.update_one(
            {"_id": reset_record["_id"]},
            {"$set": {"used": True, "used_at": datetime.utcnow()}}
        )
        
        # Get user email for logging (masked)
        user = await db.users.find_one({"_id": reset_record["user_id"]})
        if user:
            email = user.get("email", "unknown")
            logging.info(f"Password successfully reset for user: {email[:3]}***@{email.split('@')[1]}")
        
        return {"message": "Password has been reset successfully. You can now log in with your new password."}
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Reset password error: {e}")
        raise HTTPException(status_code=500, detail="Failed to reset password")


# ==================== CLEANUP EXPIRED TOKENS (Background task) ====================

@api_router.post("/auth/cleanup-expired-tokens")
async def cleanup_expired_tokens():
    """Clean up expired password reset tokens (can be called periodically)"""
    try:
        # Delete tokens older than 24 hours
        cutoff_time = datetime.utcnow() - timedelta(hours=24)
        result = await db.password_resets.delete_many({
            "expires_at": {"$lt": cutoff_time}
        })
        
        logging.info(f"Cleaned up {result.deleted_count} expired password reset tokens")
        return {"deleted_count": result.deleted_count}
        
    except Exception as e:
        logging.error(f"Cleanup error: {e}")
        raise HTTPException(status_code=500, detail="Failed to cleanup tokens")

