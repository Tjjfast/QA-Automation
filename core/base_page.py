"""
Base page object model for WorkflowPro UI tests.
All page objects should inherit from this class.
"""
import os
import time
from typing import Optional, List, Dict, Any, Union, Tuple
from urllib.parse import urljoin
from playwright.sync_api import Page, Locator, expect

from utilities.wait_utils import WaitUtils
from utilities.logger import get_logger

class BasePage:
    """Base class for all page objects."""
    
    # Page URL (relative to base URL)
    PATH = "/"
    
    # Page title (for verification)
    PAGE_TITLE = ""
    
    # Page load timeout in seconds
    PAGE_LOAD_TIMEOUT = 30
    
    # Common locators (shared across all pages)
    class Locators:
        # Common elements
        LOADING_INDICATOR = "[data-testid='loading-indicator']"
        TOAST_MESSAGE = "[role='alert']"
        MODAL = ".modal"
        MODAL_CLOSE_BUTTON = f"{MODAL} [data-testid='close-button']"
        
        # Common buttons
        SUBMIT_BUTTON = "button[type='submit']"
        CANCEL_BUTTON = "button:has-text('Cancel')"
        CONFIRM_BUTTON = "button:has-text('Confirm')"
        
        # Navigation
        NAV_MENU = "[data-testid='nav-menu']"
        NAV_ITEM = f"{NAV_MENU} [role='menuitem']"
    
    def __init__(self, page: Page, base_url: str = None):
        """Initialize the page object.
        
        Args:
            page: Playwright Page instance
            base_url: Base URL of the application
        """
        self.page = page
        self.base_url = base_url or os.getenv('WEB_BASE_URL', 'http://localhost:3000')
        self.logger = get_logger(self.__class__.__name__)
        self.wait_utils = WaitUtils(page, timeout=self.PAGE_LOAD_TIMEOUT)
    
    @property
    def url(self) -> str:
        """Get the full URL of the page.
        
        Returns:
            str: The full URL including base URL and path
        """
        return urljoin(self.base_url, self.PATH)
    
    def get_locator(self, selector: str) -> Locator:
        """Get a locator for the given selector.
        
        Args:
            selector: CSS or XPath selector to find the element
            
        Returns:
            Locator: Playwright locator for the element
        """
        return self.page.locator(selector)
    
    # Navigation
    def navigate(self, path: str = None):
        """Navigate to the page URL.
        
        Args:
            path: Optional path to append to the base URL
        """
        url = urljoin(self.base_url, path) if path else urljoin(self.base_url, self.PATH)
        self.logger.info(f"Navigating to: {url}")
        self.page.goto(url)
        self.wait_for_page_load()
    
    def reload(self):
        """Reload the current page."""
        self.logger.info("Reloading page")
        self.page.reload()
        self.wait_for_page_load()
    
    def wait_for_page_load(self, timeout: int = None):
        """Wait for the page to finish loading.
        
        Args:
            timeout: Maximum time to wait in seconds
        """
        timeout = timeout or self.PAGE_LOAD_TIMEOUT
        self.logger.debug(f"Waiting for page to load (timeout: {timeout}s)")
        
        # Wait for network to be idle
        self.page.wait_for_load_state("networkidle", timeout=timeout * 1000)
        
        # Wait for loading indicator to disappear if present
        if self.is_element_visible(self.Locators.LOADING_INDICATOR, timeout=1):
            self.wait_utils.wait_for_element_to_disappear(
                self.Locators.LOADING_INDICATOR,
                timeout=timeout
            )
        
        # Verify page title if specified
        if self.PAGE_TITLE:
            self.wait_utils.wait_for_page_title(self.PAGE_TITLE, timeout=timeout)
    
    # Element interaction
    def click(self, selector: str, timeout: int = None) -> None:
        """Click an element.
        
        Args:
            selector: CSS or XPath selector
            timeout: Maximum time to wait in seconds
        """
        self.logger.debug(f"Clicking element: {selector}")
        element = self.wait_utils.wait_for_clickable(selector, timeout)
        element.click()
    
    def type_text(self, selector: str, text: str, timeout: int = None) -> None:
        """Type text into an input field.
        
        Args:
            selector: CSS or XPath selector of the input field
            text: Text to type
            timeout: Maximum time to wait in seconds
        """
        self.logger.debug(f"Typing '{text}' into {selector}")
        element = self.wait_utils.wait_for_clickable(selector, timeout)
        element.clear()
        element.fill(text)
    
    def select_dropdown(self, selector: str, value: str, by_text: bool = False) -> None:
        """Select an option from a dropdown.
        
        Args:
            selector: CSS or XPath selector of the dropdown
            value: Value or text of the option to select
            by_text: If True, select by visible text; otherwise by value
        """
        self.logger.debug(f"Selecting '{value}' from {selector}")
        if by_text:
            self.page.select_option(selector, label=value)
        else:
            self.page.select_option(selector, value=value)
    
    # Element state verification
    def is_element_visible(self, selector: str, timeout: int = 5) -> bool:
        """Check if an element is visible.
        
        Args:
            selector: CSS or XPath selector
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if element is visible, False otherwise
        """
        try:
            self.wait_utils.wait_for_element_visible(selector, timeout=timeout)
            return True
        except Exception:
            return False
    
    def is_text_visible(self, text: str, exact: bool = False, timeout: int = 5) -> bool:
        """Check if text is visible on the page.
        
        Args:
            text: Text to look for
            exact: If True, match exact text; otherwise, partial match
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if text is found, False otherwise
        """
        try:
            if exact:
                self.page.get_by_text(text, exact=True).first.wait_for(state="visible", timeout=timeout * 1000)
            else:
                self.page.get_by_text(text).first.wait_for(state="visible", timeout=timeout * 1000)
            return True
        except Exception:
            return False
    
    # Alerts and modals
    def accept_alert(self, prompt_text: str = None):
        """Accept a browser alert.
        
        Args:
            prompt_text: Text to enter in a prompt dialog
        """
        self.logger.info("Accepting alert")
        with self.page.expect_event('dialog') as dialog_info:
            if prompt_text is not None:
                dialog_info.value.accept(prompt_text)
            else:
                dialog_info.value.accept()
    
    def dismiss_alert(self):
        """Dismiss a browser alert."""
        self.logger.info("Dismissing alert")
        with self.page.expect_event('dialog') as dialog_info:
            dialog_info.value.dismiss()
    
    def close_modal(self, selector: str = None):
        """Close a modal dialog.
        
        Args:
            selector: Optional selector for the modal close button
        """
        selector = selector or self.Locators.MODAL_CLOSE_BUTTON
        if self.is_element_visible(selector):
            self.click(selector)
    
    # Screenshots
    def take_screenshot(self, name: str = None) -> str:
        """Take a screenshot of the current page.
        
        Args:
            name: Name of the screenshot file (without extension)
            
        Returns:
            str: Path to the screenshot file
        """
        if not hasattr(self, 'screenshot_dir'):
            self.screenshot_dir = os.path.join('reports', 'screenshots')
            os.makedirs(self.screenshot_dir, exist_ok=True)
        
        if not name:
            name = f"screenshot_{int(time.time())}"
        
        if not name.endswith('.png'):
            name += '.png'
            
        screenshot_path = os.path.join(self.screenshot_dir, name)
        self.page.screenshot(path=screenshot_path, full_page=True)
        self.logger.info(f"Screenshot saved to: {screenshot_path}")
        return screenshot_path
    
    # Page object factory
    def create_page(self, page_class, *args, **kwargs):
        """Create a new page object instance.
        
        Args:
            page_class: The page class to instantiate
            *args, **kwargs: Arguments to pass to the page class constructor
            
        Returns:
            Instance of the specified page class
        """
        return page_class(self.page, *args, **kwargs)
    
    # Utility methods
    def get_current_url(self) -> str:
        """Get the current page URL."""
        return self.page.url
    
    def get_page_title(self) -> str:
        """Get the current page title."""
        return self.page.title()
    
    def switch_to_tab(self, index: int = 0):
        """Switch to a browser tab by index.
        
        Args:
            index: Tab index (0-based)
        """
        self.page.browser_context.pages[index].bring_to_front()
    
    def scroll_to_element(self, selector: str):
        """Scroll to an element.
        
        Args:
            selector: CSS or XPath selector of the element to scroll to
        """
        element = self.page.locator(selector).first
        element.scroll_into_view_if_needed()
