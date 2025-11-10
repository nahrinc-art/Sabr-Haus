#!/usr/bin/env python3
"""
Additional Backend API Testing for Sabr Haus - Testing missing endpoints from review request
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "https://islamic-growth-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "sabrhaus.additional@example.com"
TEST_USER_PASSWORD = "TestPassword123!"
TEST_USER_NAME = "Sabr Additional Tester"

# Global variables
auth_token = None
user_id = None
friend_user_id = None
friend_token = None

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

def setup_test_user():
    """Setup test user for additional tests"""
    print_test_header("Setup Test User")
    
    global auth_token, user_id
    
    # Register user
    unique_email = f"additional_test_{int(time.time())}@sabrhaus.com"
    
    payload = {
        "email": unique_email,
        "password": TEST_USER_PASSWORD,
        "name": TEST_USER_NAME
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            auth_token = data.get("access_token")
            user_id = data.get("user", {}).get("id")
            
            if auth_token and user_id:
                print_result(True, f"Test user setup successful: {unique_email}")
                return True
            else:
                print_result(False, "Setup response missing token or user_id")
                return False
        else:
            print_result(False, f"Setup failed with status {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Setup error: {str(e)}")
        return False

def test_profile_update():
    """Test PUT /api/auth/profile endpoint"""
    print_test_header("Profile Update")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Test profile update with all fields
    profile_data = {
        "name": "Updated Sabr Tester",
        "bio": "Testing Sabr Haus backend APIs for deployment",
        "city": "Mecca",
        "birthday": "1990-01-01",
        "phone_number": "+1234567890",
        "preferences": {
            "morning_reminder": "07:00",
            "evening_reminder": "21:00",
            "notifications_enabled": True,
            "spiritual_focus": ["patience", "gratitude"]
        },
        "privacy": {
            "profile": "public",
            "location": "friends",
            "birthday": "private"
        }
    }
    
    try:
        response = requests.put(f"{BASE_URL}/auth/profile", json=profile_data, headers=headers)
        
        if response.status_code == 200:
            updated_profile = response.json()
            
            # Verify updates were applied
            if (updated_profile.get("name") == profile_data["name"] and
                updated_profile.get("bio") == profile_data["bio"] and
                updated_profile.get("city") == profile_data["city"] and
                updated_profile.get("birthday") == profile_data["birthday"] and
                updated_profile.get("phone_number") == profile_data["phone_number"]):
                
                print_result(True, "Profile update successful", updated_profile)
                return True
            else:
                print_result(False, "Profile data not updated correctly", updated_profile)
                return False
        else:
            print_result(False, f"Profile update failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Profile update error: {str(e)}")
        return False

def setup_friend_user():
    """Setup a second user for friend system testing"""
    print_test_header("Setup Friend User")
    
    global friend_user_id, friend_token
    
    # Register friend user
    friend_email = f"friend_test_{int(time.time())}@sabrhaus.com"
    
    payload = {
        "email": friend_email,
        "password": TEST_USER_PASSWORD,
        "name": "Friend Tester"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            friend_token = data.get("access_token")
            friend_user_id = data.get("user", {}).get("id")
            
            if friend_token and friend_user_id:
                print_result(True, f"Friend user setup successful: {friend_email}")
                return True
            else:
                print_result(False, "Friend setup response missing token or user_id")
                return False
        else:
            print_result(False, f"Friend setup failed with status {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Friend setup error: {str(e)}")
        return False

def test_user_search():
    """Test GET /api/users/search endpoint"""
    print_test_header("User Search")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        # Search for users with "test" in name or email
        response = requests.get(f"{BASE_URL}/users/search?query=test", headers=headers)
        
        if response.status_code == 200:
            users = response.json()
            if isinstance(users, list):
                print_result(True, f"User search returned {len(users)} results", {"count": len(users)})
                return True
            else:
                print_result(False, "User search response is not a list", users)
                return False
        else:
            print_result(False, f"User search failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"User search error: {str(e)}")
        return False

def test_send_friend_request():
    """Test POST /api/friends/request endpoint"""
    print_test_header("Send Friend Request")
    
    if not auth_token or not friend_user_id:
        print_result(False, "Missing auth token or friend user ID")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        # Send friend request using query parameter
        response = requests.post(f"{BASE_URL}/friends/request?receiver_id={friend_user_id}", headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print_result(True, "Friend request sent successfully", result)
            return True
        else:
            print_result(False, f"Send friend request failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Send friend request error: {str(e)}")
        return False

def test_get_friend_requests():
    """Test GET /api/friends/requests endpoint"""
    print_test_header("Get Friend Requests")
    
    if not friend_token:
        print_result(False, "No friend token available")
        return False
    
    headers = {"Authorization": f"Bearer {friend_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/friends/requests", headers=headers)
        
        if response.status_code == 200:
            requests_list = response.json()
            if isinstance(requests_list, list):
                print_result(True, f"Retrieved {len(requests_list)} friend requests", {"count": len(requests_list)})
                return True, requests_list
            else:
                print_result(False, "Friend requests response is not a list", requests_list)
                return False, []
        else:
            print_result(False, f"Get friend requests failed with status {response.status_code}", response.json())
            return False, []
    except Exception as e:
        print_result(False, f"Get friend requests error: {str(e)}")
        return False, []

def test_accept_friend_request():
    """Test POST /api/friends/accept/{request_id} endpoint"""
    print_test_header("Accept Friend Request")
    
    if not friend_token:
        print_result(False, "No friend token available")
        return False
    
    # Get friend requests first
    success, requests_list = test_get_friend_requests()
    if not success or not requests_list:
        print_result(False, "No friend requests to accept")
        return False
    
    request_id = requests_list[0]["id"]
    headers = {"Authorization": f"Bearer {friend_token}"}
    
    try:
        response = requests.post(f"{BASE_URL}/friends/accept/{request_id}", headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print_result(True, "Friend request accepted successfully", result)
            return True
        else:
            print_result(False, f"Accept friend request failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Accept friend request error: {str(e)}")
        return False

def test_get_friends():
    """Test GET /api/friends endpoint"""
    print_test_header("Get Friends List")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/friends", headers=headers)
        
        if response.status_code == 200:
            friends = response.json()
            if isinstance(friends, list):
                print_result(True, f"Retrieved {len(friends)} friends", {"count": len(friends)})
                return True
            else:
                print_result(False, "Friends response is not a list", friends)
                return False
        else:
            print_result(False, f"Get friends failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get friends error: {str(e)}")
        return False

def test_community_feed_friends():
    """Test GET /api/feed/friends endpoint"""
    print_test_header("Community Feed - Friends")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/feed/friends", headers=headers)
        
        if response.status_code == 200:
            feed = response.json()
            if isinstance(feed, list):
                print_result(True, f"Retrieved friends feed with {len(feed)} posts", {"count": len(feed)})
                return True
            else:
                print_result(False, "Friends feed response is not a list", feed)
                return False
        else:
            print_result(False, f"Get friends feed failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get friends feed error: {str(e)}")
        return False

def test_community_feed_discover():
    """Test GET /api/feed/discover endpoint"""
    print_test_header("Community Feed - Discover")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/feed/discover", headers=headers)
        
        if response.status_code == 200:
            feed = response.json()
            if isinstance(feed, list):
                print_result(True, f"Retrieved discover feed with {len(feed)} posts", {"count": len(feed)})
                return True
            else:
                print_result(False, "Discover feed response is not a list", feed)
                return False
        else:
            print_result(False, f"Get discover feed failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Get discover feed error: {str(e)}")
        return False

def create_public_journal_entry():
    """Create a public journal entry for feed testing"""
    print_test_header("Create Public Journal Entry")
    
    if not friend_token:
        print_result(False, "No friend token available")
        return False
    
    headers = {"Authorization": f"Bearer {friend_token}"}
    
    entry_data = {
        "content": "Alhamdulillah for this beautiful day! Feeling grateful for all of Allah's blessings. May we all find peace and patience in our daily struggles.",
        "mood": "Grateful",
        "spiritual_tags": ["Gratitude", "Peace", "Reflection"],
        "privacy": "public"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/journal/entries", json=entry_data, headers=headers)
        
        if response.status_code == 200:
            entry = response.json()
            print_result(True, "Created public journal entry for feed testing", {"entry_id": entry["id"]})
            return True, entry["id"]
        else:
            print_result(False, f"Create public entry failed with status {response.status_code}", response.json())
            return False, None
    except Exception as e:
        print_result(False, f"Create public entry error: {str(e)}")
        return False, None

def test_like_post():
    """Test POST /api/posts/{post_id}/like endpoint"""
    print_test_header("Like Post")
    
    if not auth_token:
        print_result(False, "No auth token available")
        return False
    
    # Create a public journal entry first
    success, entry_id = create_public_journal_entry()
    if not success or not entry_id:
        print_result(False, "Could not create entry to like")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.post(f"{BASE_URL}/posts/{entry_id}/like?post_type=journal", headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print_result(True, "Post liked successfully", result)
            return True
        else:
            print_result(False, f"Like post failed with status {response.status_code}", response.json())
            return False
    except Exception as e:
        print_result(False, f"Like post error: {str(e)}")
        return False

def run_additional_tests():
    """Run all additional backend tests"""
    print("\n" + "="*80)
    print("SABR HAUS ADDITIONAL BACKEND API TESTING")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    results = {}
    
    # Setup
    if not setup_test_user():
        print("Failed to setup test user. Aborting tests.")
        return
    
    if not setup_friend_user():
        print("Failed to setup friend user. Some tests may fail.")
    
    # Profile Management
    results["Profile Update"] = test_profile_update()
    
    # Friend System
    results["User Search"] = test_user_search()
    results["Send Friend Request"] = test_send_friend_request()
    results["Accept Friend Request"] = test_accept_friend_request()
    results["Get Friends List"] = test_get_friends()
    
    # Community Feed
    results["Community Feed - Friends"] = test_community_feed_friends()
    results["Community Feed - Discover"] = test_community_feed_discover()
    results["Like Post"] = test_like_post()
    
    # Summary
    print("\n" + "="*80)
    print("ADDITIONAL TESTS SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n{'='*80}")
    print(f"ADDITIONAL TESTS: {passed}/{total} tests passed ({(passed/total)*100:.1f}%)")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    return results

if __name__ == "__main__":
    run_additional_tests()