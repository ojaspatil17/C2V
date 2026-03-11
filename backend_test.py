#!/usr/bin/env python3
"""
Backend API Test Suite for Service Marketplace Platform
Tests all API endpoints as specified in the review request
"""

import requests
import json
from typing import Dict, Optional, Any
import sys
import time

class ServiceMarketplaceAPITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.customer_token = None
        self.vendor_token = None
        self.customer_data = {}
        self.vendor_data = {}
        self.vendor_id = None
        self.service_ids = {}
        self.booking_id = None
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        
    def log_test(self, test_name: str, success: bool, details: str = ""):
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        if not success:
            print("   ---")
    
    def make_request(self, method: str, endpoint: str, data: dict = None, 
                    token: str = None, params: dict = None) -> tuple[bool, dict]:
        """Make HTTP request and return (success, response_data)"""
        url = f"{self.api_url}{endpoint}"
        headers = {}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'
            
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, headers=headers, params=params, timeout=10)
            elif method.upper() == 'POST':
                response = self.session.post(url, headers=headers, json=data, timeout=10)
            elif method.upper() == 'PUT':
                response = self.session.put(url, headers=headers, json=data, timeout=10)
            else:
                return False, {"error": f"Unsupported method: {method}"}
                
            response_data = {}
            try:
                response_data = response.json()
            except:
                response_data = {"text": response.text, "status_code": response.status_code}
                
            return response.status_code < 400, response_data
            
        except requests.exceptions.RequestException as e:
            return False, {"error": str(e)}
    
    def test_auth_register_customer(self) -> bool:
        """Test customer registration"""
        print("\n=== Testing Customer Registration ===")
        
        customer_data = {
            "name": "John Customer",
            "email": "john@customer.com", 
            "phone": "9876543210",
            "password": "password123",
            "role": "customer"
        }
        
        success, response = self.make_request('POST', '/auth/register', customer_data)
        
        if success and 'access_token' in response:
            self.customer_token = response['access_token']
            self.customer_data = response.get('user', {})
            self.log_test("Customer Registration", True, f"User ID: {self.customer_data.get('id')}")
            return True
        else:
            self.log_test("Customer Registration", False, f"Response: {response}")
            return False
    
    def test_auth_register_vendor(self) -> bool:
        """Test vendor registration"""
        print("\n=== Testing Vendor Registration ===")
        
        vendor_data = {
            "name": "Mike Mechanic",
            "email": "mike@mechanic.com",
            "phone": "9876543211", 
            "password": "password123",
            "role": "vendor"
        }
        
        success, response = self.make_request('POST', '/auth/register', vendor_data)
        
        if success and 'access_token' in response:
            self.vendor_token = response['access_token']
            self.vendor_data = response.get('user', {})
            self.log_test("Vendor Registration", True, f"User ID: {self.vendor_data.get('id')}")
            return True
        else:
            self.log_test("Vendor Registration", False, f"Response: {response}")
            return False
    
    def test_auth_login(self) -> bool:
        """Test login functionality"""
        print("\n=== Testing Login ===")
        
        # Test customer login
        login_data = {
            "email": "john@customer.com",
            "password": "password123"
        }
        
        success, response = self.make_request('POST', '/auth/login', login_data)
        customer_login_success = success and 'access_token' in response
        self.log_test("Customer Login", customer_login_success)
        
        # Test vendor login
        login_data = {
            "email": "mike@mechanic.com", 
            "password": "password123"
        }
        
        success, response = self.make_request('POST', '/auth/login', login_data)
        vendor_login_success = success and 'access_token' in response
        self.log_test("Vendor Login", vendor_login_success)
        
        return customer_login_success and vendor_login_success
    
    def test_auth_me(self) -> bool:
        """Test get current user endpoint"""
        print("\n=== Testing Get Current User ===")
        
        # Test with customer token
        success, response = self.make_request('GET', '/auth/me', token=self.customer_token)
        customer_me_success = success and response.get('role') == 'customer'
        self.log_test("Get Customer Profile", customer_me_success)
        
        # Test with vendor token
        success, response = self.make_request('GET', '/auth/me', token=self.vendor_token)
        vendor_me_success = success and response.get('role') == 'vendor'
        self.log_test("Get Vendor Profile", vendor_me_success)
        
        return customer_me_success and vendor_me_success
    
    def test_services_api(self) -> bool:
        """Test services API endpoints"""
        print("\n=== Testing Services API ===")
        
        # Get service categories
        success, response = self.make_request('GET', '/services/categories')
        categories_success = success and isinstance(response, list) and len(response) > 0
        self.log_test("Get Service Categories", categories_success, f"Found {len(response) if success else 0} categories")
        
        # Get all services
        success, response = self.make_request('GET', '/services')
        services_success = success and isinstance(response, list)
        if services_success:
            # Store service IDs for later use
            for service in response:
                service_name = service.get('name', '').lower()
                if 'car repair' in service_name:
                    self.service_ids['car_repair'] = service.get('_id')
        
        self.log_test("Get All Services", services_success, f"Found {len(response) if success else 0} services")
        
        # Filter by home category
        success, response = self.make_request('GET', '/services', params={'category': 'home'})
        home_services_success = success and isinstance(response, list)
        self.log_test("Get Home Services", home_services_success, f"Found {len(response) if success else 0} home services")
        
        # Filter by vehicle category
        success, response = self.make_request('GET', '/services', params={'category': 'vehicle'})
        vehicle_services_success = success and isinstance(response, list)
        self.log_test("Get Vehicle Services", vehicle_services_success, f"Found {len(response) if success else 0} vehicle services")
        
        return categories_success and services_success and home_services_success and vehicle_services_success
    
    def test_vendor_registration(self) -> bool:
        """Test vendor shop registration"""
        print("\n=== Testing Vendor Shop Registration ===")
        
        shop_data = {
            "shop_name": "Mike's Auto Repair",
            "shop_address": "123 Main Street, City Center",
            "opening_time": "09:00",
            "closing_time": "18:00"
        }
        
        success, response = self.make_request('POST', '/vendors/register', shop_data, token=self.vendor_token)
        
        if success and '_id' in response:
            self.vendor_id = response['_id']
            self.log_test("Vendor Shop Registration", True, f"Shop ID: {self.vendor_id}")
            return True
        else:
            self.log_test("Vendor Shop Registration", False, f"Response: {response}")
            return False
    
    def test_vendor_management(self) -> bool:
        """Test vendor shop management endpoints"""
        print("\n=== Testing Vendor Management ===")
        
        # Get my shop details
        success, response = self.make_request('GET', '/vendors/my-shop', token=self.vendor_token)
        my_shop_success = success and response.get('shop_name') == "Mike's Auto Repair"
        self.log_test("Get My Shop Details", my_shop_success)
        
        # Get all vendors
        success, response = self.make_request('GET', '/vendors')
        all_vendors_success = success and isinstance(response, list)
        self.log_test("Get All Vendors", all_vendors_success, f"Found {len(response) if success else 0} vendors")
        
        return my_shop_success and all_vendors_success
    
    def test_vendor_services(self) -> bool:
        """Test vendor services management"""
        print("\n=== Testing Vendor Services ===")
        
        if not self.service_ids.get('car_repair'):
            self.log_test("Add Vendor Service", False, "Car Repair service ID not found")
            return False
        
        # Add a service
        service_data = {
            "service_id": self.service_ids['car_repair'],
            "price": 500.0,
            "description": "Complete car repair services", 
            "is_available": True
        }
        
        success, response = self.make_request('POST', '/vendor-services', service_data, token=self.vendor_token)
        add_service_success = success and 'service_id' in response
        self.log_test("Add Vendor Service", add_service_success)
        
        if not self.vendor_id:
            self.log_test("Get Vendor Services", False, "Vendor ID not available")
            return False
        
        # Get vendor's services
        success, response = self.make_request('GET', f'/vendor-services/{self.vendor_id}')
        get_services_success = success and isinstance(response, list)
        self.log_test("Get Vendor Services", get_services_success, f"Found {len(response) if success else 0} services")
        
        return add_service_success and get_services_success
    
    def test_customer_booking_flow(self) -> bool:
        """Test customer booking flow"""
        print("\n=== Testing Customer Booking Flow ===")
        
        if not self.service_ids.get('car_repair'):
            self.log_test("Customer Booking Flow", False, "Car Repair service ID not found")
            return False
        
        # Get vendors offering Car Repair service
        success, response = self.make_request('GET', '/vendors', 
                                            params={'service_id': self.service_ids['car_repair']})
        vendors_success = success and isinstance(response, list) and len(response) > 0
        self.log_test("Get Vendors for Service", vendors_success, f"Found {len(response) if success else 0} vendors")
        
        if not vendors_success:
            return False
            
        # Use the first vendor for booking
        vendor = response[0]
        vendor_id = vendor['_id']
        
        # Create a booking
        booking_data = {
            "vendor_id": vendor_id,
            "service_id": self.service_ids['car_repair']
        }
        
        success, response = self.make_request('POST', '/bookings', booking_data, token=self.customer_token)
        
        if success and '_id' in response:
            self.booking_id = response['_id']
            
            # Check 10% discount calculation
            original_price = response.get('original_price', 0)
            discount_amount = response.get('discount_amount', 0)
            final_price = response.get('final_price', 0)
            
            expected_discount = original_price * 0.10
            expected_final = original_price - expected_discount
            
            discount_correct = (abs(discount_amount - expected_discount) < 0.01 and 
                              abs(final_price - expected_final) < 0.01)
            
            self.log_test("Create Booking", True, f"Booking ID: {self.booking_id}")
            self.log_test("10% Discount Applied", discount_correct, 
                         f"Original: {original_price}, Discount: {discount_amount}, Final: {final_price}")
            
            booking_success = True
        else:
            self.log_test("Create Booking", False, f"Response: {response}")
            booking_success = False
            discount_correct = False
        
        # Get customer's bookings
        success, response = self.make_request('GET', '/bookings', token=self.customer_token)
        customer_bookings_success = success and isinstance(response, list)
        self.log_test("Get Customer Bookings", customer_bookings_success, f"Found {len(response) if success else 0} bookings")
        
        return booking_success and discount_correct and customer_bookings_success
    
    def test_vendor_booking_management(self) -> bool:
        """Test vendor booking management"""
        print("\n=== Testing Vendor Booking Management ===")
        
        if not self.booking_id:
            self.log_test("Vendor Booking Management", False, "No booking ID available")
            return False
        
        # Get vendor's bookings
        success, response = self.make_request('GET', '/bookings/vendor', token=self.vendor_token)
        vendor_bookings_success = success and isinstance(response, list)
        self.log_test("Get Vendor Bookings", vendor_bookings_success, f"Found {len(response) if success else 0} bookings")
        
        # Accept the booking
        status_data = {"status": "accepted"}
        success, response = self.make_request('PUT', f'/bookings/{self.booking_id}/status', 
                                            status_data, token=self.vendor_token)
        accept_success = success and response.get('status') == 'accepted'
        self.log_test("Accept Booking", accept_success)
        
        # Mark booking as completed
        status_data = {"status": "completed"}
        success, response = self.make_request('PUT', f'/bookings/{self.booking_id}/status',
                                            status_data, token=self.vendor_token)
        complete_success = success and response.get('status') == 'completed'
        self.log_test("Complete Booking", complete_success)
        
        return vendor_bookings_success and accept_success and complete_success
    
    def test_reviews(self) -> bool:
        """Test review system"""
        print("\n=== Testing Reviews ===")
        
        if not self.booking_id or not self.vendor_id:
            self.log_test("Reviews", False, "Booking ID or Vendor ID not available")
            return False
        
        # Create a review
        review_data = {
            "booking_id": self.booking_id,
            "vendor_id": self.vendor_id,
            "rating": 5,
            "comment": "Excellent service!"
        }
        
        success, response = self.make_request('POST', '/reviews', review_data, token=self.customer_token)
        create_review_success = success and 'rating' in response
        self.log_test("Create Review", create_review_success)
        
        # Get vendor reviews
        success, response = self.make_request('GET', f'/reviews/vendor/{self.vendor_id}')
        get_reviews_success = success and isinstance(response, list)
        self.log_test("Get Vendor Reviews", get_reviews_success, f"Found {len(response) if success else 0} reviews")
        
        # Check if vendor rating was updated
        success, response = self.make_request('GET', f'/vendors/{self.vendor_id}')
        vendor_rating_updated = success and response.get('rating', 0) > 0
        self.log_test("Vendor Rating Updated", vendor_rating_updated, f"Current rating: {response.get('rating', 0) if success else 'N/A'}")
        
        return create_review_success and get_reviews_success and vendor_rating_updated
    
    def run_all_tests(self) -> bool:
        """Run all test scenarios"""
        print("🚀 Starting Service Marketplace API Tests")
        print(f"Backend URL: {self.base_url}")
        print(f"API URL: {self.api_url}")
        
        all_tests_passed = True
        
        # Run tests in sequence
        tests = [
            self.test_auth_register_customer,
            self.test_auth_register_vendor, 
            self.test_auth_login,
            self.test_auth_me,
            self.test_services_api,
            self.test_vendor_registration,
            self.test_vendor_management,
            self.test_vendor_services,
            self.test_customer_booking_flow,
            self.test_vendor_booking_management,
            self.test_reviews
        ]
        
        for test in tests:
            try:
                result = test()
                if not result:
                    all_tests_passed = False
            except Exception as e:
                print(f"❌ FAIL {test.__name__} - Exception: {str(e)}")
                all_tests_passed = False
        
        print(f"\n{'='*50}")
        if all_tests_passed:
            print("🎉 ALL TESTS PASSED!")
        else:
            print("❌ SOME TESTS FAILED!")
        print(f"{'='*50}")
        
        return all_tests_passed

def main():
    # Get backend URL from environment or use default
    backend_url = "https://neighborhood-pro-3.preview.emergentagent.com"
    
    print(f"Testing Service Marketplace Platform Backend")
    print(f"Backend URL: {backend_url}")
    
    tester = ServiceMarketplaceAPITester(backend_url)
    success = tester.run_all_tests()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()