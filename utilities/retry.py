"""
Retry utilities for handling flaky operations in tests.
"""
import time
import random
import logging
from typing import TypeVar, Type, Callable, Any, Optional, List, Tuple, Dict, Union
from functools import wraps

# Type variable for generic function typing
F = TypeVar('F', bound=Callable[..., Any])

# Default logger
logger = logging.getLogger(__name__)

class RetryError(Exception):
    """Custom exception for retry-related errors."""
    def __init__(self, message: str, last_exception: Optional[Exception] = None):
        super().__init__(message)
        self.last_exception = last_exception

def retry(
    exceptions: Union[Type[Exception], Tuple[Type[Exception], ...]] = Exception,
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    log_retry: bool = True
) -> Callable[[F], F]:
    """
    Decorator to retry a function with exponential backoff.
    
    Args:
        exceptions: Exception(s) to catch and retry on
        max_attempts: Maximum number of attempts (including the first one)
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Multiplier for the delay between retries
        jitter: Whether to add random jitter to the delay
        log_retry: Whether to log retry attempts
        
    Returns:
        Decorated function with retry logic
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 0
            delay = initial_delay
            last_exception = None
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    attempt += 1
                    last_exception = e
                    
                    if attempt >= max_attempts:
                        logger.error(
                            "%s failed after %d attempts. Last error: %s",
                            func.__name__, max_attempts, str(e),
                            exc_info=True
                        )
                        raise RetryError(
                            f"{func.__name__} failed after {max_attempts} attempts",
                            last_exception=e
                        ) from e
                    
                    # Calculate next delay with backoff and jitter
                    delay = min(initial_delay * (backoff_factor ** (attempt - 1)), max_delay)
                    if jitter:
                        delay = random.uniform(0, delay)
                    
                    if log_retry:
                        logger.warning(
                            "%s failed with %s. Retrying in %.2f seconds (attempt %d/%d)...",
                            func.__name__, str(e), delay, attempt + 1, max_attempts
                        )
                    
                    time.sleep(delay)
            
            # This should never be reached due to the raise in the except block
            raise RetryError(
                f"{func.__name__} failed after {max_attempts} attempts",
                last_exception=last_exception
            )
        
        return wrapper  # type: ignore
    
    return decorator


def retry_on_condition(
    condition: Callable[[Any], bool],
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    log_retry: bool = True
) -> Callable[[F], F]:
    """
    Decorator to retry a function based on its return value.
    
    Args:
        condition: Function that takes the return value and returns True to retry
        max_attempts: Maximum number of attempts (including the first one)
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Multiplier for the delay between retries
        jitter: Whether to add random jitter to the delay
        log_retry: Whether to log retry attempts
        
    Returns:
        Decorated function with retry logic
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 0
            delay = initial_delay
            
            while attempt < max_attempts:
                result = func(*args, **kwargs)
                
                if not condition(result):
                    return result
                
                attempt += 1
                
                if attempt >= max_attempts:
                    logger.error(
                        "%s condition not met after %d attempts",
                        func.__name__, max_attempts
                    )
                    raise RetryError(
                        f"{func.__name__} condition not met after {max_attempts} attempts"
                    )
                
                # Calculate next delay with backoff and jitter
                delay = min(initial_delay * (backoff_factor ** (attempt - 1)), max_delay)
                if jitter:
                    delay = random.uniform(0, delay)
                
                if log_retry:
                    logger.warning(
                        "%s condition not met. Retrying in %.2f seconds (attempt %d/%d)...",
                        func.__name__, delay, attempt + 1, max_attempts
                    )
                
                time.sleep(delay)
            
            # This should never be reached due to the raise in the loop
            raise RetryError(
                f"{func.__name__} condition not met after {max_attempts} attempts"
            )
        
        return wrapper  # type: ignore
    
    return decorator


def with_retry(
    func: F,
    exceptions: Union[Type[Exception], Tuple[Type[Exception], ...]] = Exception,
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    log_retry: bool = True
) -> Any:
    """
    Function to retry a callable with exponential backoff.
    
    Args:
        func: The function to retry
        exceptions: Exception(s) to catch and retry on
        max_attempts: Maximum number of attempts (including the first one)
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Multiplier for the delay between retries
        jitter: Whether to add random jitter to the delay
        log_retry: Whether to log retry attempts
        
    Returns:
        The result of the function call if successful
        
    Raises:
        RetryError: If all retry attempts are exhausted
    """
    attempt = 0
    delay = initial_delay
    last_exception = None
    
    while attempt < max_attempts:
        try:
            return func()
        except exceptions as e:
            attempt += 1
            last_exception = e
            
            if attempt >= max_attempts:
                logger.error(
                    "%s failed after %d attempts. Last error: %s",
                    func.__name__, max_attempts, str(e),
                    exc_info=True
                )
                raise RetryError(
                    f"{func.__name__} failed after {max_attempts} attempts",
                    last_exception=e
                ) from e
            
            # Calculate next delay with backoff and jitter
            delay = min(initial_delay * (backoff_factor ** (attempt - 1)), max_delay)
            if jitter:
                delay = random.uniform(0, delay)
            
            if log_retry:
                logger.warning(
                    "%s failed with %s. Retrying in %.2f seconds (attempt %d/%d)...",
                    func.__name__, str(e), delay, attempt + 1, max_attempts
                )
            
            time.sleep(delay)
    
    # This should never be reached due to the raise in the except block
    raise RetryError(
        f"{func.__name__} failed after {max_attempts} attempts",
        last_exception=last_exception
    )
