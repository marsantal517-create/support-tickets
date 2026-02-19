#!/usr/bin/env python3
import requests
import sys
import json
from datetime import datetime
from io import BytesIO

class PolylicaTicketAPITester:
    def __init__(self, base_url="https://poly-ticket-hub.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.token = None
        self.user = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASSED"
        else:
            status = "❌ FAILED"
        
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        print(f"{status} - {name}: {details}")

    def test_health_check(self):
        """Test health endpoint"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_test("Health Check", True, f"Status: {data.get('status', 'unknown')}")
                return True
            else:
                self.log_test("Health Check", False, f"Status code: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Health Check", False, f"Exception: {str(e)}")
            return False

    def test_login(self, email="sistemas@polylico.com", password="admin"):
        """Test login with admin credentials"""
        try:
            payload = {"email": email, "password": password}
            response = requests.post(f"{self.base_url}/auth/login", json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("token")
                self.user = data.get("user")
                self.log_test("Admin Login", True, f"Logged in as: {self.user.get('name')}")
                return True
            else:
                self.log_test("Admin Login", False, f"Status: {response.status_code}, Response: {response.text}")
                return False
        except Exception as e:
            self.log_test("Admin Login", False, f"Exception: {str(e)}")
            return False

    def test_get_me(self):
        """Test get current user endpoint"""
        if not self.token:
            self.log_test("Get Current User", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/auth/me", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("Get Current User", True, f"User: {data.get('name')} - Admin: {data.get('is_admin')}")
                return True
            else:
                self.log_test("Get Current User", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Get Current User", False, f"Exception: {str(e)}")
            return False

    def test_get_stats(self):
        """Test dashboard statistics endpoint"""
        if not self.token:
            self.log_test("Get Statistics", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/stats", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                total = data.get("total_tickets", 0)
                by_status = data.get("by_status", {})
                self.log_test("Get Statistics", True, f"Total tickets: {total}, Status breakdown: {by_status}")
                return True
            else:
                self.log_test("Get Statistics", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Get Statistics", False, f"Exception: {str(e)}")
            return False

    def test_get_tickets(self):
        """Test get tickets endpoint with filters"""
        if not self.token:
            self.log_test("Get Tickets", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            
            # Test basic get tickets
            response = requests.get(f"{self.base_url}/tickets", headers=headers, timeout=10)
            if response.status_code == 200:
                tickets = response.json()
                self.log_test("Get All Tickets", True, f"Found {len(tickets)} tickets")
                
                # Test with filters
                if len(tickets) > 0:
                    # Test status filter
                    params = {"status": "Nuevo"}
                    response = requests.get(f"{self.base_url}/tickets", headers=headers, params=params, timeout=10)
                    if response.status_code == 200:
                        filtered = response.json()
                        self.log_test("Filter Tickets by Status", True, f"Found {len(filtered)} 'Nuevo' tickets")
                    else:
                        self.log_test("Filter Tickets by Status", False, f"Status: {response.status_code}")
                
                return True
            else:
                self.log_test("Get Tickets", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Get Tickets", False, f"Exception: {str(e)}")
            return False

    def test_create_ticket(self):
        """Test creating a new ticket"""
        if not self.token:
            self.log_test("Create Ticket", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            payload = {
                "title": f"Test Ticket - {datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "category": "Incidencia",
                "description": "Este es un ticket de prueba creado por el sistema automatizado de testing."
            }
            
            response = requests.post(f"{self.base_url}/tickets", json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                ticket_number = data.get("ticket_number")
                priority = data.get("priority")
                self.created_ticket_id = data.get("id")
                self.log_test("Create Ticket", True, f"Created: {ticket_number}, Priority: {priority}")
                return True
            else:
                self.log_test("Create Ticket", False, f"Status: {response.status_code}, Response: {response.text}")
                return False
        except Exception as e:
            self.log_test("Create Ticket", False, f"Exception: {str(e)}")
            return False

    def test_get_ticket_detail(self):
        """Test getting ticket detail"""
        if not self.token or not hasattr(self, 'created_ticket_id'):
            self.log_test("Get Ticket Detail", False, "No ticket ID available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/tickets/{self.created_ticket_id}", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                title = data.get("title")
                status = data.get("status")
                self.log_test("Get Ticket Detail", True, f"Title: {title}, Status: {status}")
                return True
            else:
                self.log_test("Get Ticket Detail", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Get Ticket Detail", False, f"Exception: {str(e)}")
            return False

    def test_add_comment(self):
        """Test adding comment to ticket"""
        if not self.token or not hasattr(self, 'created_ticket_id'):
            self.log_test("Add Comment", False, "No ticket ID available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            payload = {"content": f"Comentario de prueba agregado el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
            
            response = requests.post(f"{self.base_url}/tickets/{self.created_ticket_id}/comments", 
                                   json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("Add Comment", True, f"Comment added by: {data.get('user_name')}")
                return True
            else:
                self.log_test("Add Comment", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Add Comment", False, f"Exception: {str(e)}")
            return False

    def test_update_ticket(self):
        """Test updating ticket"""
        if not self.token or not hasattr(self, 'created_ticket_id'):
            self.log_test("Update Ticket", False, "No ticket ID available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            payload = {
                "status": "En Proceso",
                "description": "Descripción actualizada por el sistema de testing automatizado."
            }
            
            response = requests.put(f"{self.base_url}/tickets/{self.created_ticket_id}", 
                                  json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                new_status = data.get("status")
                self.log_test("Update Ticket", True, f"New status: {new_status}")
                return True
            else:
                self.log_test("Update Ticket", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Update Ticket", False, f"Exception: {str(e)}")
            return False

    def test_get_users(self):
        """Test get users endpoint (admin only)"""
        if not self.token:
            self.log_test("Get Users", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/users", headers=headers, timeout=10)
            
            if response.status_code == 200:
                users = response.json()
                admin_count = len([u for u in users if u.get("is_admin")])
                self.log_test("Get Users", True, f"Found {len(users)} users, {admin_count} admins")
                return True
            else:
                self.log_test("Get Users", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Get Users", False, f"Exception: {str(e)}")
            return False

    def test_constants_endpoints(self):
        """Test constants endpoints"""
        endpoints = ["departments", "statuses", "categories", "priorities"]
        all_passed = True
        
        for endpoint in endpoints:
            try:
                response = requests.get(f"{self.base_url}/constants/{endpoint}", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    key = list(data.keys())[0] if data else "unknown"
                    self.log_test(f"Get {endpoint.title()}", True, f"Retrieved {key}")
                else:
                    self.log_test(f"Get {endpoint.title()}", False, f"Status: {response.status_code}")
                    all_passed = False
            except Exception as e:
                self.log_test(f"Get {endpoint.title()}", False, f"Exception: {str(e)}")
                all_passed = False
        
        return all_passed

    def test_export_excel(self):
        """Test Excel export"""
        if not self.token:
            self.log_test("Export Excel", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/export/tickets/excel", headers=headers, timeout=15)
            
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "")
                content_length = len(response.content)
                if "spreadsheet" in content_type or content_length > 1000:
                    self.log_test("Export Excel", True, f"Excel file generated ({content_length} bytes)")
                    return True
                else:
                    self.log_test("Export Excel", False, f"Invalid content type: {content_type}")
                    return False
            else:
                self.log_test("Export Excel", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Export Excel", False, f"Exception: {str(e)}")
            return False

    def test_export_pdf(self):
        """Test PDF export"""
        if not self.token:
            self.log_test("Export PDF", False, "No token available")
            return False
            
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(f"{self.base_url}/export/tickets/pdf", headers=headers, timeout=15)
            
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "")
                content_length = len(response.content)
                if "pdf" in content_type or content_length > 1000:
                    self.log_test("Export PDF", True, f"PDF file generated ({content_length} bytes)")
                    return True
                else:
                    self.log_test("Export PDF", False, f"Invalid content type: {content_type}")
                    return False
            else:
                self.log_test("Export PDF", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Export PDF", False, f"Exception: {str(e)}")
            return False

    def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🚀 Starting Polylica Ticket System Backend API Tests")
        print("=" * 60)
        
        # Basic connectivity
        if not self.test_health_check():
            print("❌ Health check failed - stopping tests")
            return False
            
        # Authentication
        if not self.test_login():
            print("❌ Login failed - stopping tests")
            return False
            
        # Core API tests
        self.test_get_me()
        self.test_get_stats()
        self.test_get_tickets()
        self.test_create_ticket()
        self.test_get_ticket_detail()
        self.test_add_comment()
        self.test_update_ticket()
        self.test_get_users()
        self.test_constants_endpoints()
        self.test_export_excel()
        self.test_export_pdf()
        
        # Summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            failed_tests = [t for t in self.test_results if not t["success"]]
            print("❌ Failed tests:")
            for test in failed_tests:
                print(f"  - {test['test_name']}: {test['details']}")
            return False

def main():
    """Main function"""
    tester = PolylicaTicketAPITester()
    success = tester.run_all_tests()
    
    # Save test results
    results = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_tests": tester.tests_run,
            "passed_tests": tester.tests_passed,
            "success_rate": (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0
        },
        "test_details": tester.test_results
    }
    
    try:
        with open("/tmp/backend_test_results.json", "w") as f:
            json.dump(results, f, indent=2)
        print(f"\n💾 Test results saved to /tmp/backend_test_results.json")
    except Exception as e:
        print(f"⚠️ Could not save results: {e}")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())