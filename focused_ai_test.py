#!/usr/bin/env python3

import requests
import json
import time
from datetime import datetime

# Backend URL
BACKEND_URL = "https://islamic-growth-1.preview.emergentagent.com/api"

class FocusedAITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.auth_token = None
        self.user_id = None
        
    def register_test_user(self):
        """Register a test user for authentication"""
        timestamp = int(time.time())
        user_data = {
            "email": f"ai_test_{timestamp}@example.com",
            "password": "TestPassword123!",
            "name": "AI Test User"
        }
        
        response = requests.post(f"{self.base_url}/auth/register", json=user_data)
        if response.status_code == 200:
            data = response.json()
            self.auth_token = data["access_token"]
            self.user_id = data["user"]["id"]
            print(f"✅ Test user registered: {user_data['email']}")
            return True
        else:
            print(f"❌ Failed to register test user: {response.status_code} - {response.text}")
            return False
    
    def get_headers(self):
        """Get headers with authentication"""
        return {
            "Authorization": f"Bearer {self.auth_token}",
            "Content-Type": "application/json"
        }
    
    def send_chat_message(self, message):
        """Send a chat message and return the response"""
        data = {"message": message}
        response = requests.post(
            f"{self.base_url}/chat/message", 
            json=data, 
            headers=self.get_headers(),
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Chat message failed: {response.status_code} - {response.text}")
            return None
    
    def clear_chat_history(self):
        """Clear chat history"""
        response = requests.delete(
            f"{self.base_url}/chat/clear", 
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Clear chat history failed: {response.status_code} - {response.text}")
            return None
    
    def get_chat_history(self):
        """Get chat history"""
        response = requests.get(
            f"{self.base_url}/chat/history", 
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Get chat history failed: {response.status_code} - {response.text}")
            return None
    
    def test_exact_conversation_flow(self):
        """Test the EXACT conversation flow specified in the review request"""
        print("\n🔥 CRITICAL TEST: Exact Multi-turn Natural Conversation Flow")
        print("=" * 80)
        
        # Clear any existing chat history first
        clear_result = self.clear_chat_history()
        if clear_result:
            print(f"✅ Chat history cleared: {clear_result.get('message', 'Success')}")
        
        # Define the EXACT 5-message conversation sequence from review request
        conversation = [
            {
                "message": "I'm feeling overwhelmed with work and family responsibilities",
                "expected": ["greeting", "empathetic_validation", "open_question"],
                "description": "Should have greeting + empathetic validation + open question"
            },
            {
                "message": "Work deadlines are crushing me and my kids need attention", 
                "expected": ["no_greeting", "references_overwhelmed", "work_family_balance"],
                "description": "NO greeting, references 'overwhelmed' from msg 1, explores work vs family balance"
            },
            {
                "message": "I feel guilty that I'm not being a good parent",
                "expected": ["validates_guilt", "references_work_stress", "faith_reframing"],
                "description": "Validates guilt feeling, references earlier work stress, faith-based reframing"
            },
            {
                "message": "How can I balance this better?",
                "expected": ["coaching_guidance", "references_context", "practical_suggestions"],
                "description": "Coaching-style guidance referencing full conversation context, practical suggestions"
            },
            {
                "message": "Thank you, that helps",
                "expected": ["warm_acknowledgment", "reinforces_advice", "encourages_next_steps"],
                "description": "Warm acknowledgment, reinforces earlier advice, encourages next steps"
            }
        ]
        
        responses = []
        all_tests_passed = True
        
        for i, turn in enumerate(conversation, 1):
            print(f"\n--- Message {i}/5 ---")
            print(f"USER: {turn['message']}")
            print(f"EXPECTED: {turn['description']}")
            
            # Send message
            response = self.send_chat_message(turn['message'])
            if not response:
                print(f"❌ FAILED: No response for message {i}")
                all_tests_passed = False
                continue
            
            ai_message = response['message']
            responses.append(ai_message)
            print(f"AI: {ai_message}")
            
            # Analyze this specific response
            test_passed = self.analyze_specific_response(i, ai_message, turn, responses)
            if not test_passed:
                all_tests_passed = False
            
            # Small delay between messages
            time.sleep(1)
        
        # Overall conversation analysis
        print(f"\n📊 OVERALL CONVERSATION ANALYSIS")
        print("=" * 50)
        
        # Test 1: Greeting only in first message
        greeting_words = ['assalamu', 'salaam']
        greeting_responses = []
        for idx, resp in enumerate(responses):
            if any(greeting in resp.lower() for greeting in greeting_words):
                greeting_responses.append(idx + 1)
        
        if len(greeting_responses) == 1 and greeting_responses[0] == 1:
            print("✅ PASS: Greeting appears ONLY in first message")
        else:
            print(f"❌ FAIL: Greeting issue - found in messages: {greeting_responses} (should be [1] only)")
            all_tests_passed = False
        
        # Test 2: Response variety (all unique)
        unique_responses = len(set(responses))
        if unique_responses == len(responses):
            print(f"✅ PASS: All {len(responses)} responses are unique")
        else:
            print(f"❌ FAIL: Only {unique_responses}/{len(responses)} unique responses")
            all_tests_passed = False
        
        # Test 3: No repetitive fallback responses
        fallback_phrases = ["i hear you, can you tell me more", "can you tell me a bit more"]
        fallback_count = sum(1 for resp in responses if any(phrase in resp.lower() for phrase in fallback_phrases))
        if fallback_count == 0:
            print("✅ PASS: No repetitive fallback responses detected")
        else:
            print(f"❌ FAIL: Found {fallback_count} repetitive fallback responses")
            all_tests_passed = False
        
        # Test 4: Context maintenance across conversation
        context_maintained = self.check_context_maintenance(responses)
        if context_maintained:
            print("✅ PASS: Context maintained across conversation")
        else:
            print("❌ FAIL: Context not properly maintained")
            all_tests_passed = False
        
        return all_tests_passed
    
    def analyze_specific_response(self, message_num, response, turn_info, all_responses):
        """Analyze individual response for expected features"""
        response_lower = response.lower()
        passed = True
        
        if message_num == 1:
            # Message 1: Should have greeting + empathetic validation + open question
            has_greeting = any(greeting in response_lower for greeting in ['assalamu', 'salaam'])
            has_validation = any(word in response_lower for word in ['overwhelm', 'feel', 'understand', 'hear'])
            has_question = '?' in response
            
            if has_greeting:
                print("  ✅ Contains appropriate greeting")
            else:
                print("  ❌ Missing greeting in first message")
                passed = False
            
            if has_validation:
                print("  ✅ Contains empathetic validation")
            else:
                print("  ❌ Missing empathetic validation")
                passed = False
            
            if has_question:
                print("  ✅ Contains open question")
            else:
                print("  ❌ Missing open question")
                passed = False
        
        elif message_num == 2:
            # Message 2: NO greeting, references "overwhelmed", explores work vs family
            has_greeting = any(greeting in response_lower for greeting in ['assalamu', 'salaam'])
            references_overwhelmed = 'overwhelm' in response_lower or 'stress' in response_lower
            mentions_work_family = ('work' in response_lower and 'family' in response_lower) or 'deadline' in response_lower
            
            if not has_greeting:
                print("  ✅ No greeting (correct for continuation)")
            else:
                print("  ❌ Inappropriate greeting in continuation")
                passed = False
            
            if references_overwhelmed:
                print("  ✅ References overwhelmed/stress from previous message")
            else:
                print("  ❌ Missing reference to overwhelmed feeling")
                passed = False
            
            if mentions_work_family:
                print("  ✅ Explores work vs family balance")
            else:
                print("  ❌ Missing work/family balance exploration")
                passed = False
        
        elif message_num == 3:
            # Message 3: Validates guilt, references work stress, faith-based reframing
            validates_guilt = any(word in response_lower for word in ['guilt', 'feel', 'understand', 'okay'])
            references_work = any(word in response_lower for word in ['work', 'stress', 'pressure', 'deadline'])
            faith_element = any(word in response_lower for word in ['allah', 'faith', 'prophet', 'remember'])
            
            if validates_guilt:
                print("  ✅ Validates guilt feelings")
            else:
                print("  ❌ Missing guilt validation")
                passed = False
            
            if references_work:
                print("  ✅ References earlier work stress")
            else:
                print("  ❌ Missing work stress reference")
                passed = False
            
            if faith_element:
                print("  ✅ Contains faith-based reframing")
            else:
                print("  ❌ Missing faith-based reframing")
                passed = False
        
        elif message_num == 4:
            # Message 4: Coaching guidance with context and practical suggestions
            coaching_words = ['balance', 'step', 'try', 'consider', 'might', 'could', 'start', 'practice']
            has_coaching = any(word in response_lower for word in coaching_words)
            has_practical = any(word in response_lower for word in ['time', 'schedule', 'priority', 'goal', 'plan'])
            references_context = any(word in response_lower for word in ['work', 'family', 'stress', 'overwhelm'])
            
            if has_coaching:
                print("  ✅ Provides coaching-style guidance")
            else:
                print("  ❌ Missing coaching guidance")
                passed = False
            
            if has_practical:
                print("  ✅ Contains practical suggestions")
            else:
                print("  ❌ Missing practical suggestions")
                passed = False
            
            if references_context:
                print("  ✅ References conversation context")
            else:
                print("  ❌ Missing context reference")
                passed = False
        
        elif message_num == 5:
            # Message 5: Warm acknowledgment, reinforces advice, encourages next steps
            acknowledgment_words = ['welcome', 'glad', 'happy', 'good', 'wonderful']
            has_acknowledgment = any(word in response_lower for word in acknowledgment_words)
            encourages_action = any(word in response_lower for word in ['continue', 'keep', 'remember', 'practice', 'try'])
            
            if has_acknowledgment:
                print("  ✅ Warm acknowledgment present")
            else:
                print("  ❌ Missing warm acknowledgment")
                passed = False
            
            if encourages_action:
                print("  ✅ Encourages next steps")
            else:
                print("  ❌ Missing encouragement for next steps")
                passed = False
        
        return passed
    
    def check_context_maintenance(self, responses):
        """Check if context is maintained across the conversation"""
        # Check if later responses reference earlier topics
        work_family_mentioned = any(word in ' '.join(responses).lower() 
                                  for word in ['work', 'family', 'deadline', 'parent', 'balance'])
        
        # Check if responses build on each other rather than being standalone
        context_words = ['overwhelm', 'stress', 'guilt', 'balance', 'work', 'family']
        context_continuity = 0
        
        for i in range(1, len(responses)):
            current_response = responses[i].lower()
            # Check if current response references concepts from earlier messages
            if any(word in current_response for word in context_words):
                context_continuity += 1
        
        # At least 3 out of 4 follow-up responses should maintain context
        return context_continuity >= 3 and work_family_mentioned
    
    def test_chat_history_persistence(self):
        """Test that chat history is properly saved"""
        print("\n📚 TEST: Chat History Persistence")
        print("=" * 40)
        
        history = self.get_chat_history()
        if history is None:
            print("❌ Failed to retrieve chat history")
            return False
        
        # Should have 10 messages (5 user + 5 assistant from previous test)
        expected_count = 10
        actual_count = len(history)
        
        if actual_count == expected_count:
            print(f"✅ Chat history properly maintained: {actual_count} messages")
            
            # Verify message structure
            user_messages = [msg for msg in history if msg['role'] == 'user']
            ai_messages = [msg for msg in history if msg['role'] == 'assistant']
            
            if len(user_messages) == 5 and len(ai_messages) == 5:
                print("✅ Correct message distribution (5 user + 5 assistant)")
                return True
            else:
                print(f"❌ Incorrect message distribution: {len(user_messages)} user, {len(ai_messages)} assistant")
                return False
        else:
            print(f"❌ History count mismatch: expected {expected_count}, got {actual_count}")
            return False
    
    def test_new_conversation_greeting(self):
        """Test that AI greets again after clearing conversation"""
        print("\n🆕 TEST: New Conversation Greeting")
        print("=" * 40)
        
        # Clear chat history
        clear_result = self.clear_chat_history()
        if not clear_result:
            print("❌ Failed to clear chat history")
            return False
        
        print("✅ Chat history cleared")
        
        # Send new message as specified in review request
        new_message = "I'm struggling with patience"
        response = self.send_chat_message(new_message)
        if not response:
            print("❌ Failed to send new message")
            return False
        
        ai_response = response['message']
        print(f"AI Response: {ai_response}")
        
        # Should contain greeting for new conversation
        has_greeting = any(greeting in ai_response.lower() for greeting in ['assalamu', 'salaam'])
        if has_greeting:
            print("✅ AI properly greets in new conversation")
            return True
        else:
            print("❌ AI missing greeting in new conversation")
            return False
    
    def run_focused_tests(self):
        """Run the focused AI chat tests as specified in review request"""
        print("🤖 BUBU APP - FOCUSED AI CHAT TESTING (OpenAI GPT-4o)")
        print("=" * 80)
        print(f"Backend URL: {self.base_url}")
        print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("Testing natural conversation flow after OpenAI quota issue resolution")
        print("=" * 80)
        
        # Register test user
        if not self.register_test_user():
            print("❌ Cannot proceed without test user")
            return False
        
        # Run the critical tests
        test_results = []
        
        # Test 1: Multi-turn natural conversation (MOST IMPORTANT)
        print("\n🎯 RUNNING CRITICAL TEST: Multi-turn Natural Conversation")
        result1 = self.test_exact_conversation_flow()
        test_results.append(("Multi-turn Natural Conversation Flow", result1))
        
        # Test 2: Chat history persistence
        result2 = self.test_chat_history_persistence()
        test_results.append(("Chat History Persistence", result2))
        
        # Test 3: New conversation greeting
        result3 = self.test_new_conversation_greeting()
        test_results.append(("New Conversation Greeting", result3))
        
        # Final summary
        print(f"\n🏁 FINAL TEST RESULTS")
        print("=" * 80)
        
        passed_tests = 0
        for test_name, passed in test_results:
            status = "✅ PASSED" if passed else "❌ FAILED"
            print(f"{status}: {test_name}")
            if passed:
                passed_tests += 1
        
        overall_success = passed_tests == len(test_results)
        print(f"\nOverall Result: {passed_tests}/{len(test_results)} tests passed")
        
        if overall_success:
            print("\n🎉 SUCCESS: AI Chat is working with natural ChatGPT-like conversation flow!")
            print("✅ OpenAI quota issue has been resolved")
            print("✅ Context is maintained across conversation turns")
            print("✅ Responses are varied and contextually relevant")
            print("✅ Greeting behavior is appropriate (once at start only)")
            print("✅ Faith-centered coaching tone is maintained")
        else:
            print("\n⚠️  ISSUES DETECTED: Some tests failed")
            print("❌ AI chat functionality needs attention")
        
        return overall_success

if __name__ == "__main__":
    tester = FocusedAITester()
    success = tester.run_focused_tests()
    exit(0 if success else 1)