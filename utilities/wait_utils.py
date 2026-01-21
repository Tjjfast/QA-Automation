"""
Utility functions for handling waits and timeouts in UI tests.
"""
import time
from typing import Optional, Union, Callable, Tuple, Any, TypeVar
from functools import wraps

from playwright.sync_api import Page, Locator, TimeoutError as PlaywrightTimeoutError

# Type variable for generic function typing
T = TypeVar('T')  # pylint: disable=invalid-name

class WaitUtils:
    """Utility class for handling waits in Playwright tests."""
    
    def __init__(self, page: Page, timeout: float = 30.0, polling: float = 0.5):
        """
        Initialize WaitUtils with a Playwright Page object.

        Args:
            page: Playwright Page object
            timeout: Default timeout in seconds
            polling: Polling interval in seconds
        """
        self.page = page
        self.timeout = timeout * 1000  # Convert to milliseconds
        self.polling = polling
    
    def wait_for_element_visible(
        self,
        selector: str,
        timeout: Optional[float] = None
    ) -> Locator:
        """
        Wait for an element to be visible in the DOM.

        Args:
            selector: CSS or XPath selector
            timeout: Optional timeout override in seconds

        Returns:
            Playwright Locator object

        Raises:
            TimeoutError: If element is not visible within timeout
        """
        timeout = self._get_timeout(timeout)
        try:
            return self.page.locator(selector).first.wait_for(
                state="visible",
                timeout=timeout
            )
        except PlaywrightTimeoutError as e:
            raise TimeoutError(f"Element '{selector}' not visible after {timeout/1000}s") from e
    
    def wait_for_element_hidden(
        self,
        selector: str,
        timeout: Optional[float] = None
    ) -> None:
        """
        Wait for an element to be hidden or removed from the DOM.

        Args:
            selector: CSS or XPath selector
            timeout: Optional timeout override in seconds

        Raises:
            TimeoutError: If element is still visible after timeout
        """
        timeout = self._get_timeout(timeout)
        try:
            self.page.locator(selector).first.wait_for(
                state="hidden",
                timeout=timeout
            )
        except PlaywrightTimeoutError as e:
            raise TimeoutError(f"Element '{selector}' still visible after {timeout/1000}s") from e
    
    def wait_for_element_to_contain_text(
        self,
        selector: str,
        text: str,
        exact: bool = False,
        timeout: Optional[float] = None
    ) -> Locator:
        """Wait for an element to contain specific text.
        
        Args:
            selector: CSS or XPath selector
            text: Text to wait for
            exact: Whether to match exact text (default: False)
            timeout: Optional timeout override in seconds
            
        Returns:
            Playwright Locator object
            
        Raises:
            TimeoutError: If text is not found within timeout
        """
        timeout = self._get_timeout(timeout)
        element = self.page.locator(selector).first
        
        def has_text() -> bool:
            element_text = element.text_content() or ""
            return text in element_text if not exact else text == element_text.strip()
        
        if not self._wait_for_condition(has_text, timeout):
            raise TimeoutError(
                f"Element '{selector}' did not contain text '{text}' after {timeout/1000}s"
            )
        return element
    
    def wait_for_page_title(self, title: str, timeout: Optional[float] = None) -> None:
        """Wait for the page title to match the expected value.
        
        Args:
            title: Expected page title
            timeout: Optional timeout override in seconds
            
        Raises:
            TimeoutError: If page title doesn't match within timeout
        """
        timeout = self._get_timeout(timeout)
        
        def title_matches() -> bool:
            return self.page.title() == title
        
        if not self._wait_for_condition(title_matches, timeout):
            raise TimeoutError(
                f"Page title did not become '{title}' after {timeout/1000}s. "
                f"Current title: '{self.page.title()}'"
            )
    
    def wait_for_network_idle(self, timeout: Optional[float] = None) -> None:
        """Wait for the network to be idle (no ongoing requests).
        
        Args:
            timeout: Optional timeout override in seconds
        """
        timeout = self._get_timeout(timeout)
        self.page.wait_for_load_state("networkidle", timeout=timeout)
    
    def wait_for_selector_count(
        self, 
        selector: str, 
        count: int, 
        timeout: Optional[float] = None
    ) -> None:
        """Wait for a specific number of elements matching the selector.
        
        Args:
            selector: CSS or XPath selector
            count: Expected number of elements
            timeout: Optional timeout override in seconds
            
        Raises:
            TimeoutError: If expected count is not met within timeout
        """
        timeout = self._get_timeout(timeout)
        
        def has_expected_count() -> bool:
            return len(self.page.locator(selector).all()) == count
        
        if not self._wait_for_condition(has_expected_count, timeout):
            actual_count = len(self.page.locator(selector).all())
            raise TimeoutError(
                f"Expected {count} elements with selector '{selector}', "
                f"found {actual_count} after {timeout/1000}s"
            )
    
    def wait_for_condition(
        self, 
        condition: Callable[[], bool], 
        timeout: Optional[float] = None,
        message: Optional[str] = None
    ) -> bool:
        """Wait for a custom condition to return True.
        
        Args:
            condition: Callable that returns a boolean
            timeout: Optional timeout override in seconds
            message: Optional error message
            
        Returns:
            bool: True if condition was met, False otherwise
        """
        return self._wait_for_condition(condition, self._get_timeout(timeout), message)
    
    def _wait_for_condition(
        self, 
        condition: Callable[[], bool], 
        timeout: float,
        message: Optional[str] = None
    ) -> bool:
        """Internal method to wait for a condition with a timeout.
        
        Args:
            condition: Callable that returns a boolean
            timeout: Timeout in milliseconds
            message: Optional error message
            
        Returns:
            bool: True if condition was met, False otherwise
        """
        start_time = time.time()
        last_error = None
        
        while (time.time() - start_time) * 1000 < timeout:
            try:
                if condition():
                    return True
            except Exception as e:
                last_error = e
            
            time.sleep(min(0.1, self.polling))
        
        if message:
            raise TimeoutError(f"{message} (waited {timeout/1000:.1f}s)")
        elif last_error:
            raise TimeoutError(
                f"Condition not met after {timeout/1000:.1f}s. Last error: {str(last_error)}"
            )
        else:
            return False
    
    def _get_timeout(self, timeout: Optional[float]) -> float:
        """Get the timeout value, falling back to the default if None.
        
        Args:
            timeout: Optional timeout in seconds
            
        Returns:
            float: Timeout in milliseconds
        """
        return (timeout or (self.timeout / 1000)) * 1000

def wait_for_page_load(timeout: float = 30.0):
    """Decorator to wait for page load after executing a method.
    
    Args:
        timeout: Maximum time to wait in seconds
    """
    def decorator(method):
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            result = method(self, *args, **kwargs)
            self.page.wait_for_load_state("networkidle", timeout=timeout * 1000)
            return result
        return wrapper
    return decorator

def wait_for_element(selector: str, timeout: float = 30.0):
    """Decorator to wait for an element after executing a method.
    
    Args:
        selector: CSS or XPath selector
        timeout: Maximum time to wait in seconds
    """
    def decorator(method):
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            result = method(self, *args, **kwargs)
            wait_utils = WaitUtils(self.page, timeout)
            wait_utils.wait_for_element_visible(selector, timeout)
            return result
        return wrapper
    return decorator
