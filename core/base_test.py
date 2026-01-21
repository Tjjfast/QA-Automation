"""
Base test class for all WorkflowPro test cases.
Provides common setup, teardown, and utility methods.
"""
import os
import pytest
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from pathlib import Path

from core.tenant_manager import TenantManager
from core.base_api import BaseAPI
from core.browser_factory import BrowserFactory
from utilities.logger import get_logger
from utilities.retry import retry_on_failure

# Load environment variables
load_dotenv()

class BaseTest:
    """Base test class with common test functionality."""
    
    # Class variables to share state between tests
    _test_context: Dict[str, Any] = {}
    _test_metadata: Dict[str, Any] = {}
    
    @classmethod
    def setup_class(cls):
        """Setup once per test class."""
        cls.logger = get_logger(cls.__name__)
        cls.logger.info("Setting up test class")
        
        # Initialize tenant manager
        cls.tenant_manager = TenantManager()
        
        # Initialize API client
        cls.api = BaseAPI()
        
        # Initialize browser factory (will be used by UI tests)
        cls.browser_factory = BrowserFactory()
        
        # Load test data
        cls._load_test_data()
    
    def setup_method(self, method):
        """Setup before each test method."""
        test_name = method.__name__
        self.logger.info(f"\n{'='*80}\nStarting test: {test_name}\n{'='*80}")
        
        # Initialize test context
        self.test_context = {
            'test_name': test_name,
            'start_time': self._get_current_timestamp(),
            'artifacts_dir': self._create_artifacts_dir(test_name)
        }
        
        # Update class context
        self.__class__._test_context[test_name] = self.test_context
    
    def teardown_method(self, method):
        """Teardown after each test method."""
        test_name = method.__name__
        self.test_context['end_time'] = self._get_current_timestamp()
        
        # Capture test status
        test_outcome = getattr(self, '_outcome', None)
        if test_outcome and hasattr(test_outcome, 'result'):
            for test_case, _ in test_outcome.result.failures + test_outcome.result.errors:
                if test_case._testMethodName == test_name:
                    self.test_context['status'] = 'failed'
                    break
            else:
                self.test_context['status'] = 'passed'
        
        self.logger.info(f"\n{'='*80}\nFinished test: {test_name} - {self.test_context.get('status', 'unknown')}\n{'='*80}")
        
        # Clean up resources
        self._cleanup_test_resources()
    
    @classmethod
    def teardown_class(cls):
        """Teardown after all tests in class."""
        cls.logger.info("Tearing down test class")
        
        # Close all browser instances
        if hasattr(cls, 'browser_factory'):
            cls.browser_factory.close_all_browsers()
    
    def _load_test_data(self):
        """Load test data for the test class."""
        # This will be implemented to load data from config/test_data.yaml
        pass
    
    def _create_artifacts_dir(self, test_name: str) -> str:
        """Create directory for test artifacts (screenshots, logs, etc.)."""
        artifacts_dir = os.path.join('reports', 'artifacts', test_name)
        os.makedirs(artifacts_dir, exist_ok=True)
        return artifacts_dir
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.utcnow().isoformat()
    
    def _cleanup_test_resources(self):
        """Clean up any resources created during the test."""
        # Implementation for cleaning up test data, closing connections, etc.
        pass
    
    # Common assertions
    def assert_response_success(self, response, status_code=200):
        """Assert that the API response was successful."""
        assert response.status_code == status_code, \
            f"Expected status code {status_code}, got {response.status_code}. Response: {response.text}"
    
    def assert_contains(self, container, item, msg=None):
        """Assert that container contains item."""
        if msg is None:
            msg = f"{item} not found in {container}"
        assert item in container, msg
    
    # Test data helpers
    @property
    def current_tenant(self) -> str:
        """Get the current test tenant."""
        return getattr(self, '_current_tenant', os.getenv('DEFAULT_TENANT', 'company1'))
    
    @current_tenant.setter
    def current_tenant(self, tenant: str):
        """Set the current test tenant."""
        self._current_tenant = tenant
        # Update API client with tenant context
        if hasattr(self, 'api'):
            self.api.set_tenant(tenant)
    
    # Fixtures
    @pytest.fixture(autouse=True)
    def setup_test_environment(self, request):
        """Autouse fixture for test environment setup."""
        # Store test outcome for teardown
        self._outcome = request.node
        
        # Set up test metadata
        test_name = request.node.name
        self.test_context['test_name'] = test_name
        
        # Set up test markers
        self.test_context['markers'] = [marker.name for marker in request.node.own_markers]
        
        # Set up test parameters
        if hasattr(request.node, 'callspec'):
            self.test_context['params'] = dict(request.node.callspec.params)
        
        # Yield to run the test
        yield
        
        # Post-test actions
        self._capture_test_artifacts()
    
    def _capture_test_artifacts(self):
        """Capture test artifacts (screenshots, logs, etc.)."""
        if hasattr(self, 'browser') and hasattr(self.browser, 'save_screenshot'):
            screenshot_path = os.path.join(
                self.test_context['artifacts_dir'],
                f"screenshot_{self._get_current_timestamp()}.png"
            )
            try:
                self.browser.save_screenshot(screenshot_path)
                self.test_context['screenshot'] = screenshot_path
            except Exception as e:
                self.logger.warning(f"Failed to capture screenshot: {e}")


class APITestMixin:
    """Mixin for API test functionality."""
    
    @property
    def api_client(self):
        """Get the API client instance."""
        if not hasattr(self, '_api_client'):
            from core.base_api import BaseAPI
            self._api_client = BaseAPI()
        return self._api_client


class UITestMixin:
    """Mixin for UI test functionality."""
    
    @property
    def page(self):
        """Get the current page object."""
        if not hasattr(self, '_page'):
            self._page = self.browser.new_page()
        return self._page
    
    def goto(self, path: str):
        """Navigate to a URL path."""
        base_url = os.getenv('WEB_BASE_URL', 'http://localhost:3000')
        url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
        self.page.goto(url)
    
    def take_screenshot(self, name: str = None):
        """Take a screenshot."""
        if not name:
            name = f"screenshot_{self._get_current_timestamp()}.png"
        screenshot_path = os.path.join(self.test_context['artifacts_dir'], name)
        self.page.screenshot(path=screenshot_path)
        return screenshot_path
