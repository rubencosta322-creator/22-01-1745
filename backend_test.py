#!/usr/bin/env python3
"""
TradeLingo Backend API Test Suite
Tests all endpoints for the SMC trading education app
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any

class TradeLingoBETest:
    def __init__(self, base_url="https://c41c4838-2178-4cbd-9457-d170128f0304.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.test_user = None
        self.test_user_id = None
        self.test_journal_entry_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        
        # Generate unique test data
        timestamp = datetime.now().strftime("%H%M%S")
        self.test_email = f"test_{timestamp}@tradelingo.com"
        self.test_username = f"testuser_{timestamp}"
        self.test_password = "TestPass123!"

    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test results"""
        self.tests_run += 1
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    {details}")
        
        if success:
            self.tests_passed += 1
        else:
            self.failed_tests.append(f"{test_name}: {details}")

    def make_request(self, method: str, endpoint: str, data: Dict = None, expected_status: int = 200) -> tuple:
        """Make HTTP request and return success status and response"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"status_code": response.status_code, "text": response.text}
            
            return success, response_data
            
        except Exception as e:
            return False, {"error": str(e)}

    def test_health_check(self):
        """Test API health endpoint"""
        success, response = self.make_request('GET', 'health')
        self.log_test("Health Check", success, 
                     f"Status: {response.get('status', 'unknown')}" if success else f"Error: {response}")
        return success

    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, response = self.make_request('GET', '')
        expected_message = "TradeLingo API"
        if success and response.get('message') == expected_message:
            self.log_test("Root Endpoint", True, f"Message: {response.get('message')}")
            return True
        else:
            self.log_test("Root Endpoint", False, f"Expected '{expected_message}', got: {response}")
            return False

    def test_user_registration(self):
        """Test user registration"""
        user_data = {
            "username": self.test_username,
            "email": self.test_email,
            "password": self.test_password
        }
        
        success, response = self.make_request('POST', 'auth/register', user_data, 200)
        
        if success and 'id' in response:
            self.test_user = response
            self.test_user_id = response['id']
            self.log_test("User Registration", True, 
                         f"User ID: {response['id']}, Username: {response['username']}")
            return True
        else:
            self.log_test("User Registration", False, f"Response: {response}")
            return False

    def test_user_login(self):
        """Test user login"""
        login_data = {
            "email": self.test_email,
            "password": self.test_password
        }
        
        success, response = self.make_request('POST', 'auth/login', login_data, 200)
        
        if success and response.get('email') == self.test_email:
            self.log_test("User Login", True, f"Logged in as: {response['username']}")
            return True
        else:
            self.log_test("User Login", False, f"Response: {response}")
            return False

    def test_get_user(self):
        """Test get user by ID"""
        if not self.test_user_id:
            self.log_test("Get User", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'users/{self.test_user_id}')
        
        if success and response.get('id') == self.test_user_id:
            self.log_test("Get User", True, f"Retrieved user: {response['username']}")
            return True
        else:
            self.log_test("Get User", False, f"Response: {response}")
            return False

    def test_get_lessons(self):
        """Test get all lessons"""
        success, response = self.make_request('GET', 'lessons')
        
        if success and isinstance(response, list) and len(response) > 0:
            lesson_count = len(response)
            first_lesson = response[0]
            self.log_test("Get Lessons", True, 
                         f"Found {lesson_count} lessons, first: {first_lesson.get('title', 'Unknown')}")
            return True
        else:
            self.log_test("Get Lessons", False, f"Response: {response}")
            return False

    def test_get_lessons_with_user(self):
        """Test get lessons with user progress"""
        if not self.test_user_id:
            self.log_test("Get Lessons with User", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'lessons?user_id={self.test_user_id}')
        
        if success and isinstance(response, list):
            unlocked_lessons = [l for l in response if l.get('is_unlocked', False)]
            self.log_test("Get Lessons with User", True, 
                         f"Found {len(unlocked_lessons)} unlocked lessons out of {len(response)}")
            return True
        else:
            self.log_test("Get Lessons with User", False, f"Response: {response}")
            return False

    def test_get_specific_lesson(self):
        """Test get specific lesson"""
        lesson_id = "l1-1"  # First lesson should always exist
        success, response = self.make_request('GET', f'lessons/{lesson_id}')
        
        if success and response.get('id') == lesson_id:
            self.log_test("Get Specific Lesson", True, 
                         f"Retrieved lesson: {response.get('title', 'Unknown')}")
            return True
        else:
            self.log_test("Get Specific Lesson", False, f"Response: {response}")
            return False

    def test_complete_lesson(self):
        """Test lesson completion"""
        if not self.test_user_id:
            self.log_test("Complete Lesson", False, "No test user ID available")
            return False
            
        lesson_id = "l1-1"  # Complete first lesson
        completion_data = {"user_id": self.test_user_id}
        
        success, response = self.make_request('POST', f'lessons/{lesson_id}/complete', completion_data)
        
        if success and 'xp_gained' in response:
            xp_gained = response.get('xp_gained', 0)
            total_xp = response.get('total_xp', 0)
            self.log_test("Complete Lesson", True, 
                         f"Gained {xp_gained} XP, Total: {total_xp}")
            return True
        else:
            self.log_test("Complete Lesson", False, f"Response: {response}")
            return False

    def test_create_journal_entry(self):
        """Test creating journal entry"""
        if not self.test_user_id:
            self.log_test("Create Journal Entry", False, "No test user ID available")
            return False
            
        journal_data = {
            "user_id": self.test_user_id,
            "win": True,
            "confluences": ["Order Block", "Fair Value Gap", "Liquidity Sweep"],
            "description": "Test trade entry - bought at demand zone with multiple confluences",
            "reflection_change": "Would have waited for better confirmation",
            "reflection_mistakes": "Entered too early without proper confirmation",
            "reflection_proud": "Identified the setup correctly and managed risk well"
        }
        
        success, response = self.make_request('POST', 'journal', journal_data, 200)
        
        if success and 'id' in response:
            self.test_journal_entry_id = response['id']
            self.log_test("Create Journal Entry", True, 
                         f"Created entry ID: {response['id']}")
            return True
        else:
            self.log_test("Create Journal Entry", False, f"Response: {response}")
            return False

    def test_get_journal_entries(self):
        """Test getting journal entries"""
        if not self.test_user_id:
            self.log_test("Get Journal Entries", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'journal/{self.test_user_id}')
        
        if success and isinstance(response, list):
            entry_count = len(response)
            self.log_test("Get Journal Entries", True, f"Found {entry_count} journal entries")
            return True
        else:
            self.log_test("Get Journal Entries", False, f"Response: {response}")
            return False

    def test_upgrade_subscription(self):
        """Test subscription upgrade"""
        if not self.test_user_id:
            self.log_test("Upgrade Subscription", False, "No test user ID available")
            return False
            
        upgrade_data = {
            "user_id": self.test_user_id,
            "plan": "standard"
        }
        
        success, response = self.make_request('POST', 'subscription/upgrade', upgrade_data)
        
        if success and response.get('subscription') == 'standard':
            self.log_test("Upgrade Subscription", True, 
                         f"Upgraded to: {response.get('subscription')}")
            return True
        else:
            self.log_test("Upgrade Subscription", False, f"Response: {response}")
            return False

    def test_get_prop_firm_ads(self):
        """Test getting prop firm advertisements"""
        success, response = self.make_request('GET', 'ads/propfirms')
        
        if success and isinstance(response, list) and len(response) > 0:
            ad_count = len(response)
            first_ad = response[0]
            self.log_test("Get Prop Firm Ads", True, 
                         f"Found {ad_count} ads, first: {first_ad.get('name', 'Unknown')}")
            return True
        else:
            self.log_test("Get Prop Firm Ads", False, f"Response: {response}")
            return False

    def test_delete_journal_entry(self):
        """Test deleting journal entry"""
        if not self.test_journal_entry_id:
            self.log_test("Delete Journal Entry", False, "No test journal entry ID available")
            return False
            
        success, response = self.make_request('DELETE', f'journal/{self.test_journal_entry_id}')
        
        if success and response.get('message') == 'Entry deleted':
            self.log_test("Delete Journal Entry", True, "Entry deleted successfully")
            return True
        else:
            self.log_test("Delete Journal Entry", False, f"Response: {response}")
            return False

    def test_security_password_change(self):
        """Test password change functionality"""
        if not self.test_user_id:
            self.log_test("Security Password Change", False, "No test user ID available")
            return False
            
        # Test password change
        password_data = {
            "user_id": self.test_user_id,
            "current_password": self.test_password,
            "new_password": "NewTestPass123!",
            "confirm_password": "NewTestPass123!"
        }
        
        success, response = self.make_request('POST', 'security/change-password', password_data)
        
        if success and response.get('message') == 'Password changed successfully':
            self.log_test("Security Password Change", True, "Password changed successfully")
            # Update password for future tests
            self.test_password = "NewTestPass123!"
            return True
        else:
            self.log_test("Security Password Change", False, f"Response: {response}")
            return False

    def test_security_2fa_enable(self):
        """Test 2FA enable functionality"""
        if not self.test_user_id:
            self.log_test("Security 2FA Enable", False, "No test user ID available")
            return False
            
        # Test 2FA enable
        twofa_data = {
            "user_id": self.test_user_id,
            "email": self.test_email
        }
        
        success, response = self.make_request('POST', 'security/2fa/enable', twofa_data)
        
        if success and 'otp_demo' in response:
            self.otp_demo = response['otp_demo']
            self.log_test("Security 2FA Enable", True, f"OTP generated: {self.otp_demo}")
            return True
        else:
            self.log_test("Security 2FA Enable", False, f"Response: {response}")
            return False

    def test_security_2fa_verify(self):
        """Test 2FA verification"""
        if not self.test_user_id or not hasattr(self, 'otp_demo'):
            self.log_test("Security 2FA Verify", False, "No test user ID or OTP available")
            return False
            
        # Test 2FA verification
        verify_data = {
            "user_id": self.test_user_id,
            "otp_code": self.otp_demo
        }
        
        success, response = self.make_request('POST', 'security/2fa/verify', verify_data)
        
        if success and 'backup_codes' in response:
            self.backup_codes = response['backup_codes']
            self.log_test("Security 2FA Verify", True, f"2FA enabled with {len(self.backup_codes)} backup codes")
            return True
        else:
            self.log_test("Security 2FA Verify", False, f"Response: {response}")
            return False

    def test_security_2fa_status(self):
        """Test 2FA status check"""
        if not self.test_user_id:
            self.log_test("Security 2FA Status", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'security/2fa/status/{self.test_user_id}')
        
        if success and 'is_enabled' in response:
            is_enabled = response.get('is_enabled', False)
            self.log_test("Security 2FA Status", True, f"2FA enabled: {is_enabled}")
            return True
        else:
            self.log_test("Security 2FA Status", False, f"Response: {response}")
            return False

    def test_security_sessions_create(self):
        """Test session creation"""
        if not self.test_user_id:
            self.log_test("Security Sessions Create", False, "No test user ID available")
            return False
            
        success, response = self.make_request('POST', f'security/sessions/create?user_id={self.test_user_id}&device_info=Test Browser&ip_address=127.0.0.1')
        
        if success and 'session_id' in response:
            self.test_session_id = response['session_id']
            self.log_test("Security Sessions Create", True, f"Session created: {self.test_session_id}")
            return True
        else:
            self.log_test("Security Sessions Create", False, f"Response: {response}")
            return False

    def test_security_sessions_get(self):
        """Test getting user sessions"""
        if not self.test_user_id:
            self.log_test("Security Sessions Get", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'security/sessions/{self.test_user_id}')
        
        if success and isinstance(response, list):
            session_count = len(response)
            self.log_test("Security Sessions Get", True, f"Found {session_count} sessions")
            return True
        else:
            self.log_test("Security Sessions Get", False, f"Response: {response}")
            return False

    def test_security_activity_log(self):
        """Test security activity log"""
        if not self.test_user_id:
            self.log_test("Security Activity Log", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'security/activity/{self.test_user_id}?limit=10')
        
        if success and isinstance(response, list):
            activity_count = len(response)
            self.log_test("Security Activity Log", True, f"Found {activity_count} security events")
            return True
        else:
            self.log_test("Security Activity Log", False, f"Response: {response}")
            return False

    def test_security_2fa_disable(self):
        """Test 2FA disable functionality"""
        if not self.test_user_id:
            self.log_test("Security 2FA Disable", False, "No test user ID available")
            return False
            
        # Test 2FA disable
        disable_data = {
            "user_id": self.test_user_id,
            "password": self.test_password
        }
        
        success, response = self.make_request('POST', 'security/2fa/disable', disable_data)
        
        if success and response.get('message') == '2FA disabled successfully':
            self.log_test("Security 2FA Disable", True, "2FA disabled successfully")
            return True
        else:
            self.log_test("Security 2FA Disable", False, f"Response: {response}")
            return False

    def test_security_logout_all(self):
        """Test logout all sessions"""
        if not self.test_user_id:
            self.log_test("Security Logout All", False, "No test user ID available")
            return False
            
        success, response = self.make_request('POST', f'security/sessions/logout-all/{self.test_user_id}')
        
        if success and 'message' in response:
            self.log_test("Security Logout All", True, f"Logged out: {response.get('message')}")
            return True
        else:
            self.log_test("Security Logout All", False, f"Response: {response}")
            return False

    def test_interactive_exercises_get_categories(self):
        """Test getting interactive exercise categories"""
        success, response = self.make_request('GET', 'curriculum/categories')
        
        if success and isinstance(response, list) and len(response) > 0:
            category_count = len(response)
            candlesticks_category = next((c for c in response if c.get('id') == 'candlesticks'), None)
            if candlesticks_category:
                self.log_test("Interactive Categories", True, 
                             f"Found {category_count} categories, candlesticks category exists")
                return True
            else:
                self.log_test("Interactive Categories", False, "Candlesticks category not found")
                return False
        else:
            self.log_test("Interactive Categories", False, f"Response: {response}")
            return False

    def test_interactive_exercises_get_levels(self):
        """Test getting levels for candlesticks category"""
        if not self.test_user_id:
            self.log_test("Interactive Levels", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'curriculum/categories/candlesticks/levels?user_id={self.test_user_id}')
        
        if success and isinstance(response, list) and len(response) > 0:
            level_count = len(response)
            level_1 = next((l for l in response if l.get('level') == 1), None)
            if level_1 and level_1.get('is_unlocked'):
                self.log_test("Interactive Levels", True, 
                             f"Found {level_count} levels, Level 1 is unlocked")
                return True
            else:
                self.log_test("Interactive Levels", False, "Level 1 not found or not unlocked")
                return False
        else:
            self.log_test("Interactive Levels", False, f"Response: {response}")
            return False

    def test_interactive_exercises_get_exercises(self):
        """Test getting exercises for Level 1"""
        if not self.test_user_id:
            self.log_test("Interactive Exercises", False, "No test user ID available")
            return False
            
        success, response = self.make_request('GET', f'interactive/exercises/candlesticks/level/1?user_id={self.test_user_id}')
        
        if success and isinstance(response, list) and len(response) > 0:
            exercise_count = len(response)
            first_exercise = response[0]
            if 'candles' in first_exercise and 'correct_answer' in first_exercise:
                self.test_exercise_id = first_exercise.get('id')
                self.log_test("Interactive Exercises", True, 
                             f"Found {exercise_count} exercises, first exercise has candles and correct_answer")
                return True
            else:
                self.log_test("Interactive Exercises", False, "Exercise missing required fields")
                return False
        else:
            self.log_test("Interactive Exercises", False, f"Response: {response}")
            return False

    def test_interactive_exercises_submit(self):
        """Test submitting an exercise answer"""
        if not self.test_user_id or not hasattr(self, 'test_exercise_id'):
            self.log_test("Interactive Submit", False, "No test user ID or exercise ID available")
            return False
            
        # Submit a test answer (price around 100.00)
        submit_data = {
            "user_id": self.test_user_id,
            "exercise_id": self.test_exercise_id,
            "clicked_price": 100.00,
            "clicked_time": "2024-01-01"  # Use string format as expected by API
        }
        
        success, response = self.make_request('POST', 'interactive/exercises/submit', submit_data)
        
        if success and 'is_correct' in response and 'feedback' in response:
            is_correct = response.get('is_correct', False)
            xp_gained = response.get('xp_gained', 0)
            self.log_test("Interactive Submit", True, 
                         f"Answer submitted: {'Correct' if is_correct else 'Incorrect'}, XP: {xp_gained}")
            return True
        else:
            self.log_test("Interactive Submit", False, f"Response: {response}")
            return False

    def test_invalid_endpoints(self):
        """Test error handling for invalid endpoints"""
        # Test invalid lesson ID
        success, response = self.make_request('GET', 'lessons/invalid-lesson', expected_status=404)
        if success:
            self.log_test("Invalid Lesson ID (404)", True, "Correctly returned 404")
        else:
            self.log_test("Invalid Lesson ID (404)", False, f"Expected 404, got: {response}")

        # Test invalid user ID
        success, response = self.make_request('GET', 'users/invalid-user-id', expected_status=404)
        if success:
            self.log_test("Invalid User ID (404)", True, "Correctly returned 404")
        else:
            self.log_test("Invalid User ID (404)", False, f"Expected 404, got: {response}")

        # Test invalid security endpoints
        success, response = self.make_request('GET', 'security/2fa/status/invalid-user', expected_status=404)
        if not success and response.get('status_code') == 404:
            self.log_test("Invalid Security User ID (404)", True, "Correctly returned 404")
        else:
            self.log_test("Invalid Security User ID (404)", False, f"Expected 404, got: {response}")

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting TradeLingo Backend API Tests (Including Security Features)")
        print("=" * 60)
        
        # Basic connectivity tests
        self.test_health_check()
        self.test_root_endpoint()
        
        # Authentication tests
        self.test_user_registration()
        self.test_user_login()
        self.test_get_user()
        
        # Lesson tests
        self.test_get_lessons()
        self.test_get_lessons_with_user()
        self.test_get_specific_lesson()
        self.test_complete_lesson()
        
        # Journal tests
        self.test_create_journal_entry()
        self.test_get_journal_entries()
        self.test_delete_journal_entry()
        
        # Subscription tests
        self.test_upgrade_subscription()
        
        # Prop firm ads test
        self.test_get_prop_firm_ads()
        
        print("\n🔐 Testing Security Features:")
        print("-" * 30)
        
        # Security tests
        self.test_security_password_change()
        self.test_security_2fa_enable()
        self.test_security_2fa_verify()
        self.test_security_2fa_status()
        self.test_security_sessions_create()
        self.test_security_sessions_get()
        self.test_security_activity_log()
        self.test_security_2fa_disable()
        self.test_security_logout_all()
        
        # Error handling tests
        self.test_invalid_endpoints()
        
        print("\n🎯 Testing Interactive Exercise System:")
        print("-" * 40)
        
        # Interactive exercise tests
        self.test_interactive_exercises_get_categories()
        self.test_interactive_exercises_get_levels()
        self.test_interactive_exercises_get_exercises()
        self.test_interactive_exercises_submit()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary:")
        print(f"   Total Tests: {self.tests_run}")
        print(f"   Passed: {self.tests_passed}")
        print(f"   Failed: {self.tests_run - self.tests_passed}")
        print(f"   Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        if self.failed_tests:
            print(f"\n❌ Failed Tests:")
            for failed_test in self.failed_tests:
                print(f"   - {failed_test}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = TradeLingoBETest()
    success = tester.run_all_tests()
    
    # Return appropriate exit code
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())