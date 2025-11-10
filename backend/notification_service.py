import os
import logging
import httpx
from datetime import datetime, time
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

# Firebase Server Key
FIREBASE_SERVER_KEY = os.getenv("FIREBASE_SERVER_KEY")
FCM_URL = "https://fcm.googleapis.com/fcm/send"

# Aladhan API for prayer times
ALADHAN_API = "http://api.aladhan.com/v1/timingsByCity"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def send_push_notification(
    fcm_token: str,
    title: str,
    body: str,
    data: Optional[Dict] = None
) -> bool:
    """
    Send push notification via Firebase Cloud Messaging
    """
    try:
        headers = {
            "Authorization": f"key={FIREBASE_SERVER_KEY}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "to": fcm_token,
            "notification": {
                "title": title,
                "body": body,
                "sound": "default",
                "priority": "high",
            },
            "data": data or {},
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(FCM_URL, json=payload, headers=headers, timeout=10.0)
            
            if response.status_code == 200:
                logger.info(f"Push notification sent successfully: {title}")
                return True
            else:
                logger.error(f"Failed to send notification: {response.status_code} - {response.text}")
                return False
                
    except Exception as e:
        logger.error(f"Error sending push notification: {str(e)}")
        return False


async def get_prayer_times(city: str, country: str, date: Optional[str] = None) -> Optional[Dict]:
    """
    Fetch prayer times from Aladhan API
    
    Args:
        city: City name (e.g., "London", "Cairo", "New York")
        country: Country name or ISO code (e.g., "UK", "Egypt", "USA")
        date: Optional date in DD-MM-YYYY format (defaults to today)
    
    Returns:
        Dictionary with prayer times or None if failed
    """
    try:
        params = {
            "city": city,
            "country": country,
            "method": 2  # Islamic Society of North America (ISNA)
        }
        
        if date:
            params["date"] = date
            
        async with httpx.AsyncClient() as client:
            response = await client.get(ALADHAN_API, params=params, timeout=10.0)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("code") == 200:
                    timings = data["data"]["timings"]
                    
                    # Return formatted prayer times
                    return {
                        "fajr": timings.get("Fajr"),
                        "dhuhr": timings.get("Dhuhr"),
                        "asr": timings.get("Asr"),
                        "maghrib": timings.get("Maghrib"),
                        "isha": timings.get("Isha"),
                        "date": data["data"]["date"]["readable"],
                        "city": city,
                        "country": country,
                    }
                else:
                    logger.error(f"Aladhan API error: {data.get('status')}")
                    return None
            else:
                logger.error(f"Failed to fetch prayer times: {response.status_code}")
                return None
                
    except Exception as e:
        logger.error(f"Error fetching prayer times: {str(e)}")
        return None


async def send_prayer_notification(fcm_token: str, prayer_name: str, prayer_time: str):
    """Send prayer time notification"""
    title = f"Time for {prayer_name} Prayer"
    body = f"It's {prayer_time}. Take a moment to pray and reconnect with Allah."
    
    data = {
        "type": "prayer",
        "prayer_name": prayer_name,
        "time": prayer_time,
    }
    
    await send_push_notification(fcm_token, title, body, data)


async def send_gratitude_notification(fcm_token: str, prompt: str):
    """Send daily gratitude reflection notification"""
    title = "Daily Gratitude Reflection"
    body = prompt
    
    data = {
        "type": "gratitude",
        "action": "journal",
    }
    
    await send_push_notification(fcm_token, title, body, data)


async def send_ayah_notification(fcm_token: str, ayah_text: str, reference: str):
    """Send Quran Ayah of the day notification"""
    title = "Ayah of the Day"
    body = f'"{ayah_text}" — {reference}'
    
    data = {
        "type": "ayah",
        "reference": reference,
        "action": "save_favorite",
    }
    
    await send_push_notification(fcm_token, title, body, data)


async def send_hadith_notification(fcm_token: str, hadith_text: str, reference: str):
    """Send Hadith of the day notification"""
    title = "Hadith of the Day"
    body = f'The Prophet (pbuh) said: "{hadith_text}" — {reference}'
    
    data = {
        "type": "hadith",
        "reference": reference,
        "action": "save_favorite",
    }
    
    await send_push_notification(fcm_token, title, body, data)


# Gratitude prompts for daily rotation
GRATITUDE_PROMPTS = [
    "What are you grateful to Allah for today?",
    "Recall a blessing from today and note it down.",
    "Name a moment you felt close to Allah today.",
    "What small kindness did you experience or give today?",
    "Which of Allah's blessings brought you peace today?",
    "What challenge today taught you patience or gratitude?",
    "Reflect on someone who made your day better. How can you thank them?",
]


def get_daily_gratitude_prompt(day_of_year: int) -> str:
    """Get rotating gratitude prompt based on day of year"""
    index = day_of_year % len(GRATITUDE_PROMPTS)
    return GRATITUDE_PROMPTS[index]
