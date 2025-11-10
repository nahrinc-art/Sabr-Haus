import requests
import json
import time
from datetime import datetime

# Backend URL from environment
BASE_URL = "https://islamic-growth-1.preview.emergentagent.com/api"

# Test user credentials
TEST_EMAIL = "test123@bubu.app"
TEST_PASSWORD = "testpass123"
TEST_NAME = "Test User"

# Global token storage
auth_token = None
user_id = None

def print_test_header(test_name):
    print(f"\n{'='*80}")
    print(f"TEST: {test_name}")
    print(f"{'='*80}")

def print_result(success, message, response=None):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")
    if response:
        print(f"Response: {json.dumps(response, indent=2)}")
    print()

def test_auth_register():
    """Test user registration"""
    print_test_header("User Registration")
    
    # Use unique email with timestamp to avoid conflicts
    unique_email = f"test_{int(time.time())}@bubu.app"
    
    payload = {
        "email": unique_email,
        "password": TEST_PASSWORD,
        "name": TEST_NAME
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            global auth_token, user_id
            auth_token = data.get("access_token")
            user_id = data.get("user", {}).get("id")
            
            if auth_token and user_id:
                print_result(True, f"User registered successfully with email: {unique_email}", data)
                return True
            else:
                print_result(False, "Registration response missing token or user_id", data)
                return False
        else:
            print_result(False, f"Registration failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Registration error: {str(e)}")
        return False

def test_auth_login():
    """Test user login with existing credentials"""
    print_test_header("User Login")
    
    # First register a user
    unique_email = f"login_test_{int(time.time())}@bubu.app"
    register_payload = {
        "email": unique_email,
        "password": TEST_PASSWORD,
        "name": TEST_NAME
    }
    
    try:
        # Register
        requests.post(f"{BASE_URL}/auth/register", json=register_payload)
        
        # Now login
        login_payload = {
            "email": unique_email,
            "password": TEST_PASSWORD
        }
        
        response = requests.post(f"{BASE_URL}/auth/login", json=login_payload)
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            
            if token:
                print_result(True, "Login successful", data)
                return True
            else:
                print_result(False, "Login response missing token", data)
                return False
        else:
            print_result(False, f"Login failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Login error: {str(e)}")
        return False

def test_auth_me():
    """Test getting current user info"""
    print_test_header("Get Current User Info")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("id") and data.get("email"):
                print_result(True, "Successfully retrieved user info", data)
                return True
            else:
                print_result(False, "User info incomplete", data)
                return False
        else:
            print_result(False, f"Get user info failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get user info error: {str(e)}")
        return False

def test_chat_clear():
    """Test clearing chat history"""
    print_test_header("AI Chat - Clear History")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.delete(f"{BASE_URL}/chat/clear", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print_result(True, "Chat history cleared successfully", data)
            return True
        else:
            print_result(False, f"Clear chat failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Clear chat error: {str(e)}")
        return False

def test_multi_turn_conversation():
    """Test multi-turn conversation for context maintenance - CRITICAL TEST"""
    print_test_header("AI Chat - Multi-Turn Conversation Context Test")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Clear chat first for clean test
    print("🧹 Clearing chat history for clean test...")
    clear_success = test_chat_clear()
    if not clear_success:
        print_result(False, "Failed to clear chat history before test")
        return False
    
    # Test conversation sequence as specified in requirements
    conversation = [
        "I'm feeling stressed about work",
        "It's the deadlines and my boss's expectations", 
        "I feel like I'm not good enough",
        "How can I manage this better?",
        "Thank you, that's really helpful"
    ]
    
    responses = []
    greeting_count = 0
    context_issues = []
    
    print(f"\n🎯 Testing {len(conversation)} message conversation...")
    
    for i, message in enumerate(conversation):
        print(f"\n--- Message {i+1}/{len(conversation)} ---")
        print(f"USER: {message}")
        
        payload = {"message": message}
        
        try:
            response = requests.post(f"{BASE_URL}/chat/message", json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                ai_response = data.get("message", "")
                responses.append(ai_response)
                
                print(f"AI: {ai_response[:150]}{'...' if len(ai_response) > 150 else ''}")
                
                # Check for greetings
                greeting_words = ["assalamu'alaikum", "salaam", "peace be upon you"]
                if any(greeting.lower() in ai_response.lower() for greeting in greeting_words):
                    greeting_count += 1
                    print(f"👋 Greeting detected in response {i+1}")
                
                # Brief pause between messages
                time.sleep(2)
                
            else:
                print_result(False, f"Message {i+1} failed with status {response.status_code}", response.json())
                return False
        except Exception as e:
            print_result(False, f"Message {i+1} error: {str(e)}")
            return False
    
    # Analysis
    print(f"\n📊 CONVERSATION ANALYSIS:")
    print(f"   • Total messages sent: {len(conversation)}")
    print(f"   • Total responses received: {len(responses)}")
    print(f"   • Greetings detected: {greeting_count}")
    
    # Check greeting behavior
    if greeting_count > 1:
        context_issues.append(f"Multiple greetings detected ({greeting_count}), should only greet once at start")
    elif greeting_count == 0:
        context_issues.append("No greeting detected in first response")
    
    # Check for repetitive responses
    repetitive_phrases = ["i hear you, can you tell me more", "tell me more", "can you elaborate"]
    repetitive_count = 0
    for response in responses:
        if any(phrase in response.lower() for phrase in repetitive_phrases):
            repetitive_count += 1
    
    if repetitive_count >= 3:
        context_issues.append(f"Too many repetitive responses ({repetitive_count})")
    
    # Check for context references in later messages
    work_mentioned = any("work" in resp.lower() or "deadline" in resp.lower() or "boss" in resp.lower() 
                       for resp in responses[1:3])
    if not work_mentioned:
        context_issues.append("AI didn't reference work context in follow-up messages")
    
    # Check response variety
    unique_responses = len(set(responses))
    if unique_responses < len(responses) * 0.8:  # At least 80% unique
        context_issues.append(f"Responses not varied enough ({unique_responses}/{len(responses)} unique)")
    
    # Results
    success = len(context_issues) == 0
    
    if success:
        print_result(True, "Multi-turn conversation test PASSED", {
            "greeting_behavior": "Appropriate (once only)" if greeting_count == 1 else f"Issues: {greeting_count} greetings",
            "context_maintained": "Yes",
            "response_variety": f"{unique_responses}/{len(responses)} unique responses",
            "repetitive_responses": repetitive_count
        })
    else:
        print_result(False, "Multi-turn conversation test FAILED", {
            "issues": context_issues,
            "greeting_count": greeting_count,
            "repetitive_responses": repetitive_count,
            "work_context_maintained": work_mentioned
        })
    
    return success

def test_chat_message():
    """Test sending chat messages and getting AI responses"""
    print_test_header("AI Chat - Send Message")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    test_messages = [
        "I'm feeling stressed about work. How can I find peace?",
        "I want to be more grateful in my daily life",
        "How can I practice patience when things are difficult?"
    ]
    
    all_passed = True
    
    for msg in test_messages:
        payload = {"message": msg}
        
        try:
            response = requests.post(f"{BASE_URL}/chat/message", json=payload, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                ai_response = data.get("message")
                
                if ai_response and len(ai_response) > 20:
                    # Check if response is coaching-style (contains questions)
                    has_question = "?" in ai_response
                    is_reflective = any(word in ai_response.lower() for word in ["reflect", "think", "consider", "what", "how"])
                    
                    if has_question or is_reflective:
                        print_result(True, f"AI provided coaching-style response to: '{msg[:50]}...'", {"response_preview": ai_response[:200] + "..."})
                    else:
                        print_result(True, f"AI responded but may not be coaching-style: '{msg[:50]}...'", {"response_preview": ai_response[:200] + "..."})
                else:
                    print_result(False, f"AI response too short or missing for: '{msg}'", data)
                    all_passed = False
            else:
                print_result(False, f"Chat message failed with status {response.status_code}", response.json())
                all_passed = False
        except Exception as e:
            print_result(False, f"Chat message error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_new_conversation_after_clear():
    """Test that AI greets again after clearing chat (new conversation)"""
    print_test_header("AI Chat - New Conversation After Clear")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Clear chat
    clear_success = test_chat_clear()
    if not clear_success:
        print_result(False, "Failed to clear chat")
        return False
    
    # Send new message
    payload = {"message": "Hello after clearing chat"}
    
    try:
        response = requests.post(f"{BASE_URL}/chat/message", json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            ai_response = data.get("message", "")
            
            # Check if AI greets (should treat as new conversation)
            greeting_words = ["assalamu'alaikum", "salaam", "peace be upon you"]
            has_greeting = any(greeting.lower() in ai_response.lower() for greeting in greeting_words)
            
            if has_greeting:
                print_result(True, "AI correctly treats message after clear as new conversation (greeting present)", {
                    "response_preview": ai_response[:200] + "..."
                })
                return True
            else:
                print_result(False, "AI didn't greet after chat clear (should treat as new conversation)", {
                    "response_preview": ai_response[:200] + "..."
                })
                return False
        else:
            print_result(False, f"Message after clear failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Message after clear error: {str(e)}")
        return False

def test_chat_history():
    """Test retrieving chat history"""
    print_test_header("AI Chat - Get History")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/chat/history", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_result(True, f"Retrieved chat history with {len(data)} messages", {"message_count": len(data)})
                return True
            else:
                print_result(False, "Chat history is not a list", data)
                return False
        else:
            print_result(False, f"Get chat history failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get chat history error: {str(e)}")
        return False

def test_seed_resources():
    """Seed resources if not already seeded"""
    print_test_header("Seed Resources (Setup)")
    
    try:
        response = requests.post(f"{BASE_URL}/seed-resources")
        
        if response.status_code == 200:
            data = response.json()
            print_result(True, "Resources seeded or already exist", data)
            return True
        else:
            print_result(False, f"Seed resources failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Seed resources error: {str(e)}")
        return False

def test_library_get_all():
    """Test getting all resources"""
    print_test_header("Resource Library - Get All Resources")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/library/resources", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                print_result(True, f"Retrieved {len(data)} resources", {"count": len(data), "first_resource": data[0] if data else None})
                return True
            else:
                print_result(False, "No resources found or invalid format", data)
                return False
        else:
            print_result(False, f"Get resources failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get resources error: {str(e)}")
        return False

def test_library_filter_by_type():
    """Test filtering resources by type"""
    print_test_header("Resource Library - Filter by Type (ayah)")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/library/resources?type=ayah", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                # Check if all returned resources are of type 'ayah'
                all_ayah = all(r.get("type") == "ayah" for r in data)
                if all_ayah:
                    print_result(True, f"Retrieved {len(data)} ayah resources", {"count": len(data)})
                    return True
                else:
                    print_result(False, "Some resources are not of type 'ayah'", data)
                    return False
            else:
                print_result(False, "Invalid response format", data)
                return False
        else:
            print_result(False, f"Filter resources failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Filter resources error: {str(e)}")
        return False

def test_library_search():
    """Test searching resources"""
    print_test_header("Resource Library - Search (patience)")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/library/resources?search=patience", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                print_result(True, f"Search found {len(data)} resources containing 'patience'", {"count": len(data)})
                return True
            else:
                print_result(False, "Search returned no results", data)
                return False
        else:
            print_result(False, f"Search resources failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Search resources error: {str(e)}")
        return False

def test_library_favorites():
    """Test adding, getting, and removing favorites"""
    print_test_header("Resource Library - Favorites")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        # First get a resource to favorite
        response = requests.get(f"{BASE_URL}/library/resources", headers=headers)
        if response.status_code != 200 or not response.json():
            print_result(False, "Cannot get resources to test favorites")
            return False
        
        resource_id = response.json()[0]["id"]
        
        # Add to favorites
        add_response = requests.post(f"{BASE_URL}/library/favorites?resource_id={resource_id}", headers=headers)
        
        if add_response.status_code != 200:
            print_result(False, f"Add favorite failed with status {add_response.status_code}", add_response.json())
            return False
        
        print_result(True, "Added resource to favorites", add_response.json())
        
        # Get favorites
        get_response = requests.get(f"{BASE_URL}/library/favorites", headers=headers)
        
        if get_response.status_code == 200:
            favorites = get_response.json()
            if isinstance(favorites, list):
                print_result(True, f"Retrieved {len(favorites)} favorites", {"count": len(favorites)})
            else:
                print_result(False, "Favorites response is not a list", favorites)
                return False
        else:
            print_result(False, f"Get favorites failed with status {get_response.status_code}", get_response.json())
            return False
        
        # Remove from favorites
        delete_response = requests.delete(f"{BASE_URL}/library/favorites/{resource_id}", headers=headers)
        
        if delete_response.status_code == 200:
            print_result(True, "Removed resource from favorites", delete_response.json())
            return True
        else:
            print_result(False, f"Remove favorite failed with status {delete_response.status_code}", delete_response.json())
            return False
            
    except Exception as e:
        print_result(False, f"Favorites test error: {str(e)}")
        return False

def test_journal_create():
    """Test creating journal entries"""
    print_test_header("Journal - Create Entry")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    test_entries = [
        {
            "content": "Today I practiced patience when dealing with a difficult situation at work. Alhamdulillah.",
            "mood": "Peaceful",
            "spiritual_tags": ["Practiced Sabr", "Reflected"]
        },
        {
            "content": "Feeling grateful for all the blessings in my life. Made time for extra prayers today.",
            "mood": "Grateful",
            "spiritual_tags": ["Prayed", "Grateful"]
        }
    ]
    
    all_passed = True
    
    for entry in test_entries:
        try:
            response = requests.post(f"{BASE_URL}/journal/entries", json=entry, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") and data.get("content"):
                    print_result(True, f"Created journal entry with mood: {entry['mood']}", data)
                else:
                    print_result(False, "Journal entry response incomplete", data)
                    all_passed = False
            else:
                print_result(False, f"Create journal entry failed with status {response.status_code}", response.json())
                all_passed = False
        except Exception as e:
            print_result(False, f"Create journal entry error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_journal_get():
    """Test getting journal entries"""
    print_test_header("Journal - Get Entries")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/journal/entries", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_result(True, f"Retrieved {len(data)} journal entries", {"count": len(data)})
                return True
            else:
                print_result(False, "Journal entries response is not a list", data)
                return False
        else:
            print_result(False, f"Get journal entries failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get journal entries error: {str(e)}")
        return False

def test_journal_mood_stats():
    """Test getting mood statistics"""
    print_test_header("Journal - Mood Statistics")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/journal/mood-stats", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "total_entries" in data and "mood_counts" in data:
                print_result(True, "Retrieved mood statistics", data)
                return True
            else:
                print_result(False, "Mood stats response incomplete", data)
                return False
        else:
            print_result(False, f"Get mood stats failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get mood stats error: {str(e)}")
        return False

def test_journal_delete_functionality():
    """Comprehensive test for journal entry delete functionality"""
    print_test_header("Journal - DELETE Functionality (Comprehensive)")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Step 1: Create test entries for deletion
    print("\n📝 Step 1: Creating test journal entries for deletion...")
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
                print(f"   ✅ Created entry {i+1}: {entry['id'][:8]}... (mood: {entry['mood']})")
            else:
                print(f"   ❌ Failed to create entry {i+1}: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Error creating entry {i+1}: {str(e)}")
    
    if len(created_entries) == 0:
        print_result(False, "Failed to create any test entries for deletion")
        return False
    
    # Step 2: Get initial state
    print(f"\n📊 Step 2: Getting initial state...")
    try:
        entries_response = requests.get(f"{BASE_URL}/journal/entries", headers=headers)
        mood_response = requests.get(f"{BASE_URL}/journal/mood-stats", headers=headers)
        
        if entries_response.status_code == 200 and mood_response.status_code == 200:
            initial_entries = entries_response.json()
            initial_mood_stats = mood_response.json()
            initial_count = len(initial_entries)
            print(f"   📋 Initial entries count: {initial_count}")
            print(f"   📊 Initial mood stats: {initial_mood_stats.get('mood_counts', {})}")
        else:
            print_result(False, "Failed to get initial state")
            return False
    except Exception as e:
        print_result(False, f"Error getting initial state: {str(e)}")
        return False
    
    # Step 3: Test valid delete
    print(f"\n🗑️ Step 3: Testing valid entry deletion...")
    entry_to_delete = created_entries[0]
    entry_id = entry_to_delete["id"]
    
    try:
        delete_response = requests.delete(f"{BASE_URL}/journal/entries/{entry_id}", headers=headers)
        
        if delete_response.status_code in [200, 204]:
            print(f"   ✅ DELETE request successful: {delete_response.status_code}")
            
            # Verify entry is actually removed
            updated_entries_response = requests.get(f"{BASE_URL}/journal/entries", headers=headers)
            if updated_entries_response.status_code == 200:
                updated_entries = updated_entries_response.json()
                updated_count = len(updated_entries)
                
                if updated_count == initial_count - 1:
                    print(f"   ✅ Entry count correctly decreased from {initial_count} to {updated_count}")
                    
                    # Check if the specific entry is gone
                    deleted_entry_found = any(e["id"] == entry_id for e in updated_entries)
                    if not deleted_entry_found:
                        print(f"   ✅ Deleted entry {entry_id[:8]}... is no longer in the list")
                    else:
                        print(f"   ❌ Deleted entry {entry_id[:8]}... still appears in the list")
                        return False
                        
                    # Verify mood stats updated
                    updated_mood_response = requests.get(f"{BASE_URL}/journal/mood-stats", headers=headers)
                    if updated_mood_response.status_code == 200:
                        updated_mood_stats = updated_mood_response.json()
                        if updated_mood_stats.get("total_entries", 0) == updated_count:
                            print(f"   ✅ Mood stats correctly updated - total entries: {updated_mood_stats.get('total_entries', 0)}")
                        else:
                            print(f"   ❌ Mood stats not updated correctly")
                            return False
                else:
                    print(f"   ❌ Entry count did not decrease correctly. Expected {initial_count - 1}, got {updated_count}")
                    return False
            else:
                print(f"   ❌ Failed to verify deletion: {updated_entries_response.status_code}")
                return False
        else:
            print(f"   ❌ DELETE failed: {delete_response.status_code} - {delete_response.text}")
            return False
    except Exception as e:
        print(f"   ❌ DELETE error: {str(e)}")
        return False
    
    # Step 4: Test delete non-existent entry (should return 404)
    print(f"\n🔍 Step 4: Testing delete non-existent entry...")
    fake_id = "nonexistent-entry-id-12345"
    
    try:
        response = requests.delete(f"{BASE_URL}/journal/entries/{fake_id}", headers=headers)
        if response.status_code == 404:
            print(f"   ✅ Correctly returned 404 for non-existent entry")
        else:
            print(f"   ❌ Expected 404, got {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"   ❌ DELETE error: {str(e)}")
        return False
    
    # Step 5: Test delete without authentication (should return 401)
    print(f"\n🚫 Step 5: Testing delete without authentication...")
    if len(created_entries) > 1:
        unauth_entry_id = created_entries[1]["id"]
        
        try:
            # Create session without auth headers
            unauth_session = requests.Session()
            response = unauth_session.delete(f"{BASE_URL}/journal/entries/{unauth_entry_id}")
            
            if response.status_code == 401:
                print(f"   ✅ Correctly returned 401 for unauthenticated request")
            else:
                print(f"   ❌ Expected 401, got {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"   ❌ DELETE error: {str(e)}")
            return False
    
    # Step 6: Test delete other user's entry
    print(f"\n👥 Step 6: Testing delete other user's entry...")
    
    # Save current auth
    current_token = auth_token
    current_user_id = user_id
    
    # Create another user
    other_email = f"otheruser_{int(time.time())}@example.com"
    other_password = "otherpass123"
    
    try:
        # Register other user
        other_register_payload = {
            "email": other_email,
            "password": other_password,
            "name": "Other User"
        }
        
        other_register_response = requests.post(f"{BASE_URL}/auth/register", json=other_register_payload)
        
        if other_register_response.status_code == 200:
            other_data = other_register_response.json()
            other_token = other_data.get("access_token")
            other_headers = {"Authorization": f"Bearer {other_token}"}
            
            # Create entry as other user
            other_entry_data = {
                "content": "This is another user's private journal entry.",
                "mood": "Happy",
                "spiritual_tags": ["Privacy", "Test"]
            }
            
            other_entry_response = requests.post(f"{BASE_URL}/journal/entries", json=other_entry_data, headers=other_headers)
            
            if other_entry_response.status_code == 200:
                other_entry = other_entry_response.json()
                other_entry_id = other_entry["id"]
                print(f"   ✅ Created entry as other user: {other_entry_id[:8]}...")
                
                # Switch back to original user and try to delete other user's entry
                original_headers = {"Authorization": f"Bearer {current_token}"}
                
                delete_other_response = requests.delete(f"{BASE_URL}/journal/entries/{other_entry_id}", headers=original_headers)
                
                if delete_other_response.status_code in [403, 404]:
                    print(f"   ✅ Correctly returned {delete_other_response.status_code} when trying to delete other user's entry")
                else:
                    print(f"   ❌ Expected 403/404, got {delete_other_response.status_code} - {delete_other_response.text}")
                    return False
            else:
                print(f"   ❌ Failed to create entry as other user: {other_entry_response.status_code}")
                return False
        else:
            print(f"   ❌ Failed to register other user: {other_register_response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error in other user test: {str(e)}")
        return False
    
    print_result(True, "All journal delete functionality tests passed", {
        "tests_completed": [
            "Valid entry deletion",
            "Entry count verification", 
            "Mood stats update verification",
            "Non-existent entry (404)",
            "Unauthenticated request (401)",
            "Other user's entry (403/404)"
        ]
    })
    
    return True

def test_reminders_create():
    """Test creating reminders"""
    print_test_header("Reminders - Create")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    test_reminders = [
        {
            "time": "08:00",
            "content_type": "ayah",
            "enabled": True
        },
        {
            "time": "20:00",
            "content_type": "hadith",
            "enabled": True
        }
    ]
    
    all_passed = True
    created_ids = []
    
    for reminder in test_reminders:
        try:
            response = requests.post(f"{BASE_URL}/reminders", json=reminder, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") and data.get("time"):
                    created_ids.append(data["id"])
                    print_result(True, f"Created reminder for {reminder['time']}", data)
                else:
                    print_result(False, "Reminder response incomplete", data)
                    all_passed = False
            else:
                print_result(False, f"Create reminder failed with status {response.status_code}", response.json())
                all_passed = False
        except Exception as e:
            print_result(False, f"Create reminder error: {str(e)}")
            all_passed = False
    
    return all_passed, created_ids

def test_reminders_get():
    """Test getting reminders"""
    print_test_header("Reminders - Get All")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/reminders", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_result(True, f"Retrieved {len(data)} reminders", {"count": len(data)})
                return True, data
            else:
                print_result(False, "Reminders response is not a list", data)
                return False, []
        else:
            print_result(False, f"Get reminders failed with status {response.status_code}", response.json())
            return False, []
    except Exception as e:
        print_result(False, f"Get reminders error: {str(e)}")
        return False, []

def test_reminders_delete():
    """Test deleting reminders"""
    print_test_header("Reminders - Delete")
    
    if not auth_token:
        print_result(False, "No auth token available. Run registration first.")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Get reminders first
    success, reminders = test_reminders_get()
    
    if not success or not reminders:
        print_result(False, "No reminders to delete")
        return False
    
    reminder_id = reminders[0]["id"]
    
    try:
        response = requests.delete(f"{BASE_URL}/reminders/{reminder_id}", headers=headers)
        
        if response.status_code == 200:
            print_result(True, f"Deleted reminder {reminder_id}", response.json())
            return True
        else:
            print_result(False, f"Delete reminder failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Delete reminder error: {str(e)}")
        return False

def run_all_tests():
    """Run all backend tests"""
    print("\n" + "="*80)
    print("BUBU APP BACKEND API TESTING")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    results = {}
    
    # Authentication Tests
    results["Register"] = test_auth_register()
    results["Login"] = test_auth_login()
    results["Get User Info"] = test_auth_me()
    
    # Seed resources for library tests
    test_seed_resources()
    
    # AI Chat Tests - CRITICAL TESTS FOR OPENAI INTEGRATION
    results["AI Chat Message"] = test_chat_message()
    results["Multi-Turn Conversation Context"] = test_multi_turn_conversation()
    results["Chat History"] = test_chat_history()
    results["Clear Chat"] = test_chat_clear()
    results["New Conversation After Clear"] = test_new_conversation_after_clear()
    
    # Resource Library Tests
    results["Get All Resources"] = test_library_get_all()
    results["Filter Resources by Type"] = test_library_filter_by_type()
    results["Search Resources"] = test_library_search()
    results["Favorites (Add/Get/Remove)"] = test_library_favorites()
    
    # Journal Tests
    results["Create Journal Entry"] = test_journal_create()
    results["Get Journal Entries"] = test_journal_get()
    results["Mood Statistics"] = test_journal_mood_stats()
    results["Journal Delete Functionality"] = test_journal_delete_functionality()
    
    # Reminders Tests
    reminder_create_result, _ = test_reminders_create()
    results["Create Reminder"] = reminder_create_result
    reminder_get_result, _ = test_reminders_get()
    results["Get Reminders"] = reminder_get_result
    results["Delete Reminder"] = test_reminders_delete()
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n{'='*80}")
    print(f"TOTAL: {passed}/{total} tests passed ({(passed/total)*100:.1f}%)")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    return results

if __name__ == "__main__":
    run_all_tests()
