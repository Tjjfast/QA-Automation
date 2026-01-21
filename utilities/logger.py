"""
Logging configuration and utilities for the test framework.
"""
import logging
import logging.handlers
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple, Type, TypeVar, Union

# Type variable for generic function typing
F = TypeVar('F', bound=Callable[..., Any])  # pylint: disable=invalid-name

# Logging levels
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}

# Default log format
DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DEFAULT_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Logging levels
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}

# Default log format
DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DEFAULT_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Log directory
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

# Global logger cache
_loggers: Dict[str, logging.Logger] = {}


def get_logger(
    name: Optional[str] = None,
    level: Optional[str] = None,
    log_file: Optional[str] = None
) -> logging.Logger:
    """Get or create a logger with the specified name and configuration.
    
    Args:
        name: Logger name (usually __name__)
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (default: logs/<name>.log)
        
    Returns:
        Configured logger instance
    """
    """Get or create a logger with the specified name and configuration.
    
    Args:
        name: Logger name (usually __name__)
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (default: logs/<name>.log)
        
    Returns:
        Configured logger instance
    """
    name = name or 'root'
    
    # Return cached logger if exists
    if name in _loggers:
        return _loggers[name]
    
    # Create logger
    logger = logging.getLogger(name)
    
    # Set log level
    log_level = LOG_LEVELS.get((level or os.getenv('LOG_LEVEL', 'INFO')).upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # Prevent duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatter
    formatter = logging.Formatter(
        fmt=os.getenv('LOG_FORMAT', DEFAULT_FORMAT),
        datefmt=os.getenv('LOG_DATE_FORMAT', DEFAULT_DATE_FORMAT)
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file or os.getenv('LOG_TO_FILE', 'true').lower() == 'true':
        log_file = log_file or os.path.join(LOG_DIR, f"{name}.log")
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Cache the logger
    _loggers[name] = logger
    
    return logger


def set_log_level(logger: logging.Logger, level: str) -> None:
    """Set the logging level for a logger.
    
    Args:
        logger: Logger instance
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    log_level = LOG_LEVELS.get(level.upper())
    if log_level is not None:
        logger.setLevel(log_level)
        for handler in logger.handlers:
            handler.setLevel(log_level)


def log_function_call(
    logger: Optional[logging.Logger] = None,
    level: str = 'DEBUG'
) -> Callable[[F], F]:
    """
    Decorator to log function calls with arguments and return values.
    
    Args:
        logger: Logger instance (default: module-level logger)
        level: Logging level (default: DEBUG)
        
    Returns:
        Decorated function with logging
    """
    def decorator(func):
        nonlocal logger
        
        if logger is None:
            logger = get_logger(func.__module__)
        
        log_level = LOG_LEVELS.get(level.upper(), logging.DEBUG)
        
        def wrapper(*args, **kwargs):
            # Log function entry
            args_repr = [repr(a) for a in args]
            kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
            signature = ", ".join(args_repr + kwargs_repr)
            
            logger.log(
                log_level,
                "Calling %s(%s)",
                func.__qualname__,
                signature
            )
            
            try:
                # Execute the function
                result = func(*args, **kwargs)
                
                # Log the result
                logger.log(
                    log_level,
                    "%s returned %r",
                    func.__qualname__,
                    result
                )
                
                return result
                
            except Exception as e:
                # Log the exception
                logger.exception(
                    "Exception in %s: %s",
                    func.__qualname__,
                    str(e)
                )
                raise
        
        # Preserve function metadata
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        wrapper.__module__ = func.__module__
        
        return wrapper
    
    return decorator


def log_execution_time(
    logger: Optional[logging.Logger] = None,
    level: str = 'DEBUG'
) -> Callable[[F], F]:
    """
    Decorator to log the execution time of a function.
    
    Args:
        logger: Logger instance (default: module-level logger)
        level: Logging level (default: DEBUG)
        
    Returns:
        Decorated function with execution time logging
    """
    def decorator(func):
        nonlocal logger
        
        if logger is None:
            logger = get_logger(func.__module__)
            
        log_level = LOG_LEVELS.get(level.upper(), logging.DEBUG)
        
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                execution_time = time.time() - start_time
                logger.log(
                    log_level,
                    "%s executed in %.4f seconds",
                    func.__qualname__,
                    execution_time
                )
        
        # Preserve function metadata
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        wrapper.__module__ = func.__module__
        
        return wrapper
    
    return decorator


# Configure root logger
def configure_root_logger() -> None:
    """Configure the root logger with default settings."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.WARNING)
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(
        logging.Formatter(
            fmt=os.getenv('LOG_FORMAT', DEFAULT_FORMAT),
            datefmt=os.getenv('LOG_DATE_FORMAT', DEFAULT_DATE_FORMAT)
        )
    )
    root_logger.addHandler(console_handler)


def configure_root_logger() -> None:
    """Configure the root logger with default settings."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.WARNING)
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(
        logging.Formatter(fmt=DEFAULT_FORMAT, datefmt=DEFAULT_DATE_FORMAT)
    )
    root_logger.addHandler(console_handler)

# Initialize root logger on import
configure_root_logger()

# Module-level logger
logger = get_logger(__name__)
