#!/usr/bin/env python3
"""
Focused test for journal entry delete functionality as requested in the review
Testing DELETE /api/journal/entries/{entry_id} endpoint
"""

import requests
import json
import time
from datetime import datetime

# Backend URL from environment
BASE_URL = "https://islamic-growth-1.preview.emergentagent.com/api"

def log(message):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

def register_or_login_user(email="testuser@example.com", password="testpass123", name="Test User"):
    """Register or login test user as specified in review"""
    log(f"🔐 Attempting to register/login user: {email}")
    
    # Try to register first
    register_data = {
        "email": email,
        "password": password,
        "name": name
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
        if response.status_code == 200:
            data = response.json()
            token = data["access_token"]
            user_id = data["user"]["id"]
            log(f"✅ User registered successfully. User ID: {user_id}")
            return token, user_id
        elif response.status_code == 400 and "already registered" in response.text:
            log("ℹ️ User already exists, attempting login...")
            # Try login
            login_data = {"email": email, "password": password}
            response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
            if response.status_code == 200:
                data = response.json()
                token = data["access_token"]
                user_id = data["user"]["id"]
                log(f"✅ User logged in successfully. User ID: {user_id}")
                return token, user_id
            else:
                log(f"❌ Login failed: {response.status_code} - {response.text}")
                return None, None
        else:
            log(f"❌ Registration failed: {response.status_code} - {response.text}")
            return None, None
    except Exception as e:
        log(f"❌ Auth error: {str(e)}")
        return None, None

def create_test_journal_entries(token):
    """Create 2-3 test journal entries as specified in review"""
    log("📝 Creating test journal entries...")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    test_entries_data = [
        {
            "content": "Today I practiced patience during a difficult conversation with my colleague. It reminded me of the importance of sabr in Islam.",
            "mood": "Peaceful",
            "spiritual_tags": ["Patience", "Reflection", "Work"]
        },
        {
            "content": "Alhamdulillah for another beautiful day. I'm grateful for my family, health, and the opportunity to grow spiritually.",
            "mood": "Grateful", 
            "spiritual_tags": ["Gratitude", "Family", "Health"]
        },
        {
            "content": "Feeling stressed about upcoming deadlines, but I'm trying to trust in Allah's plan and do my best.",
            "mood": "Anxious",
            "spiritual_tags": ["Trust", "Work", "Dua"]
        }
    ]
    
    created_entries = []
    for i, entry_data in enumerate(test_entries_data):
        try:
            response = requests.post(f"{BASE_URL}/journal/entries", json=entry_data, headers=headers)
            if response.status_code == 200:
                entry = response.json()
                created_entries.append(entry)
                log(f"✅ Created journal entry {i+1}: {entry['id'][:8]}... (mood: {entry['mood']})")
            else:
                log(f"❌ Failed to create entry {i+1}: {response.status_code} - {response.text}")
        except Exception as e:
            log(f"❌ Error creating entry {i+1}: {str(e)}")
    
    log(f"📊 Created {len(created_entries)} test journal entries")
    return created_entries

def get_journal_entries(token):
    """Get all journal entries for the user"""
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.get(f"{BASE_URL}/journal/entries", headers=headers)
        if response.status_code == 200:
            entries = response.json()
            log(f"📋 Retrieved {len(entries)} journal entries")
            return entries
        else:
            log(f"❌ Failed to get entries: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        log(f"❌ Error getting entries: {str(e)}")
        return []

def get_mood_stats(token):
    """Get mood statistics"""
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.get(f"{BASE_URL}/journal/mood-stats", headers=headers)
        if response.status_code == 200:
            stats = response.json()
            log(f"📊 Mood stats - Total entries: {stats.get('total_entries', 0)}, Mood counts: {stats.get('mood_counts', {})}")
            return stats
        else:
            log(f"❌ Failed to get mood stats: {response.status_code} - {response.text}")
            return {}
    except Exception as e:
        log(f"❌ Error getting mood stats: {str(e)}")
        return {}

def test_delete_valid_entry(token, entry_id):
    """Test deleting a valid journal entry"""
    log(f"🗑️ Testing DELETE for valid entry: {entry_id[:8]}...")
    
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.delete(f"{BASE_URL}/journal/entries/{entry_id}", headers=headers)
        if response.status_code in [200, 204]:
            log(f"✅ DELETE successful: {response.status_code}")
            return True
        else:
            log(f"❌ DELETE failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        log(f"❌ DELETE error: {str(e)}")
        return False

def test_delete_nonexistent_entry(token):
    """Test deleting a non-existent entry (should return 404)"""
    fake_id = "nonexistent-entry-id-12345"
    log(f"🔍 Testing DELETE for non-existent entry: {fake_id}")
    
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.delete(f"{BASE_URL}/journal/entries/{fake_id}", headers=headers)
        if response.status_code == 404:
            log(f"✅ Correctly returned 404 for non-existent entry")
            return True
        else:
            log(f"❌ Expected 404, got {response.status_code} - {response.text}")
            return False
    except Exception as e:
        log(f"❌ DELETE error: {str(e)}")
        return False

def test_delete_without_auth(entry_id):
    """Test deleting without authentication (should return 401 or 403)"""
    log(f"🚫 Testing DELETE without authentication for entry: {entry_id[:8]}...")
    
    # Create a session without auth headers
    try:
        response = requests.delete(f"{BASE_URL}/journal/entries/{entry_id}")
        if response.status_code in [401, 403]:
            log(f"✅ Correctly returned {response.status_code} for unauthenticated request")
            return True
        else:
            log(f"❌ Expected 401/403, got {response.status_code} - {response.text}")
            return False
    except Exception as e:
        log(f"❌ DELETE error: {str(e)}")
        return False

def test_delete_other_user_entry():
    """Test deleting an entry belonging to another user"""
    log(f"👥 Testing DELETE for another user's entry...")
    
    # Create another user
    other_email = f"otheruser_{int(time.time())}@example.com"
    other_password = "otherpass123"
    
    other_token, other_user_id = register_or_login_user(other_email, other_password, "Other User")
    if not other_token:
        log(f"❌ Failed to create other user")
        return False
    
    # Create an entry as other user
    other_headers = {"Authorization": f"Bearer {other_token}"}
    other_entry_data = {
        "content": "This is another user's private journal entry.",
        "mood": "Happy",
        "spiritual_tags": ["Privacy", "Test"]
    }
    
    try:
        response = requests.post(f"{BASE_URL}/journal/entries", json=other_entry_data, headers=other_headers)
        if response.status_code == 200:
            other_entry = response.json()
            other_entry_id = other_entry["id"]
            log(f"✅ Created entry as other user: {other_entry_id[:8]}...")
            
            # Now try to delete with original user's token
            original_token, _ = register_or_login_user()  # Get original user token
            if original_token:
                original_headers = {"Authorization": f"Bearer {original_token}"}
                
                delete_response = requests.delete(f"{BASE_URL}/journal/entries/{other_entry_id}", headers=original_headers)
                if delete_response.status_code in [403, 404]:
                    log(f"✅ Correctly returned {delete_response.status_code} when trying to delete other user's entry")
                    return True
                else:
                    log(f"❌ Expected 403/404, got {delete_response.status_code} - {delete_response.text}")
                    return False
            else:
                log(f"❌ Failed to get original user token")
                return False
        else:
            log(f"❌ Failed to create entry as other user: {response.status_code}")
            return False
    except Exception as e:
        log(f"❌ Error in other user test: {str(e)}")
        return False

def main():
    """Main test execution as specified in the review request"""
    log("🚀 Starting journal entry delete functionality tests...")
    log("=" * 60)
    
    # 1. Setup - Register/Login
    log("\n📋 SETUP: Register/Login")
    token, user_id = register_or_login_user()
    if not token:
        log("❌ CRITICAL: Failed to authenticate user")
        return False
    
    # 2. Create test entries
    log(f"\n📝 SETUP: Create test journal entries")
    initial_entries = create_test_journal_entries(token)
    if len(initial_entries) == 0:
        log("❌ CRITICAL: Failed to create test entries")
        return False
    
    # 3. Get initial entry list and mood stats
    log(f"\n📊 INITIAL STATE:")
    initial_entry_list = get_journal_entries(token)
    initial_mood_stats = get_mood_stats(token)
    initial_count = len(initial_entry_list)
    
    # 4. Test DELETE functionality
    log(f"\n🧪 TEST 1: Valid Entry Deletion")
    entry_to_delete = initial_entries[0]
    delete_success = test_delete_valid_entry(token, entry_to_delete["id"])
    
    if delete_success:
        # Verify entry is actually removed
        updated_entries = get_journal_entries(token)
        updated_count = len(updated_entries)
        
        if updated_count == initial_count - 1:
            log(f"✅ Entry count correctly decreased from {initial_count} to {updated_count}")
            
            # Check if the specific entry is gone
            deleted_entry_found = any(e["id"] == entry_to_delete["id"] for e in updated_entries)
            if not deleted_entry_found:
                log(f"✅ Deleted entry {entry_to_delete['id'][:8]}... is no longer in the list")
            else:
                log(f"❌ Deleted entry {entry_to_delete['id'][:8]}... still appears in the list")
                
            # Verify mood stats updated
            updated_mood_stats = get_mood_stats(token)
            if updated_mood_stats.get("total_entries", 0) == updated_count:
                log(f"✅ Mood stats correctly updated - total entries: {updated_mood_stats.get('total_entries', 0)}")
            else:
                log(f"❌ Mood stats not updated correctly")
        else:
            log(f"❌ Entry count did not decrease correctly. Expected {initial_count - 1}, got {updated_count}")
    
    # 5. Test edge cases
    log(f"\n🧪 TEST 2: Non-existent Entry")
    test_delete_nonexistent_entry(token)
    
    log(f"\n🧪 TEST 3: Unauthenticated Request")
    if len(initial_entries) > 1:
        test_delete_without_auth(initial_entries[1]["id"])
    
    log(f"\n🧪 TEST 4: Other User's Entry")
    test_delete_other_user_entry()
    
    log("\n" + "=" * 60)
    log("🏁 Journal delete functionality testing completed!")
    
    return True

if __name__ == "__main__":
    main()