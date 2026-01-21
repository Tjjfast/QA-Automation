"""Tests for the BasePage class."""
import pytest
from unittest.mock import MagicMock, patch
from playwright.sync_api import Page, expect
from core.base_page import BasePage

class TestBasePage:
    """Test cases for the BasePage class."""

    def test_initialization(self, page: Page):
        """Test that BasePage initializes correctly."""
        base_page = BasePage(page, "https://example.com")
        assert base_page.page == page
        assert base_page.base_url == "https://example.com"
        assert base_page.PATH == "/"

    def test_url_property(self, page: Page):
        """Test the url property returns the correct URL."""
        # Test with default path
        base_page = BasePage(page, "https://example.com")
        assert base_page.url == "https://example.com/"
        
        # Test with custom path
        class TestPage(BasePage):
            PATH = "/test"
            
        test_page = TestPage(page, "https://example.com")
        assert test_page.url == "https://example.com/test"

    def test_navigate(self, page: Page):
        """Test the navigate method loads the correct URL."""
        # Create a mock page object
        mock_page = MagicMock(spec=Page)
        
        # Create a base page with our mock
        base_page = BasePage(mock_page, "https://example.com")
        
        # Mock the wait_for_page_load method
        with patch.object(base_page, 'wait_for_page_load') as mock_wait:
            # Call the navigate method
            base_page.navigate()
            
            # Verify page.goto was called with the correct URL
            mock_page.goto.assert_called_once_with("https://example.com/")
            
            # Verify wait_for_page_load was called
            mock_wait.assert_called_once()

    def test_wait_for_page_load(self, page: Page):
        """Test the wait_for_page_load method."""
        # Create a mock for the page's wait_for_load_state method
        with patch.object(page, 'wait_for_load_state') as mock_wait:
            base_page = BasePage(page, "https://example.com")
            base_page.wait_for_page_load(timeout=10)
            
            # Verify wait_for_load_state was called with the correct parameters
            mock_wait.assert_called_once_with("networkidle", timeout=10000)

    @pytest.mark.parametrize("selector,expected_selector", [
        ("button", "button"),
        ("#id", "#id"),
        (".class", ".class"),
        ("[data-testid='test']", "[data-testid='test']"),
    ])
    def test_get_locator(self, page: Page, selector, expected_selector):
        """Test the get_locator method returns the correct locator."""
        # Create a mock page object
        mock_page = MagicMock(spec=Page)
        
        # Create a base page with our mock
        base_page = BasePage(mock_page, "https://example.com")
        
        # Call get_locator
        locator = base_page.get_locator(selector)
        
        # Verify the locator was created with the correct selector
        assert locator is not None
        mock_page.locator.assert_called_once_with(expected_selector)
