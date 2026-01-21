"""
Base API client for WorkflowPro API interactions.
Handles authentication, request/response processing, and common API operations.
"""
import os
import json
import logging
from typing import Dict, Any, Optional, Union, List, Tuple
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utilities.logger import get_logger
from utilities.retry import retry_on_failure


class APIError(Exception):
    """Custom exception for API errors."""
    def __init__(self, message: str, status_code: int = None, response=None):
        self.message = message
        self.status_code = status_code
        self.response = response
        super().__init__(self.message)


class BaseAPI:
    """Base API client for making HTTP requests to the WorkflowPro API."""
    
    def __init__(self, base_url: str = None, api_key: str = None):
        """Initialize the API client.
        
        Args:
            base_url: Base URL of the API (default: from environment)
            api_key: API key for authentication (default: from environment)
        """
        self.logger = get_logger(self.__class__.__name__)
        self.base_url = base_url or os.getenv('BASE_API_URL', 'https://api.workflowpro.com')
        self.api_key = api_key or os.getenv('API_KEY')
        self.session = self._create_session()
        self.tenant = os.getenv('DEFAULT_TENANT', 'company1')
        self._auth_token = None
        
        # Configure retry strategy
        self.max_retries = int(os.getenv('API_MAX_RETRIES', 3))
        self.retry_backoff = int(os.getenv('API_RETRY_BACKOFF', 1))
        
        # Initialize authentication if credentials are provided
        if os.getenv('API_USERNAME') and os.getenv('API_PASSWORD'):
            self.authenticate()
    
    def _create_session(self) -> requests.Session:
        """Create and configure a requests session."""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=self.retry_backoff,
            status_forcelist=[408, 429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "PUT", "DELETE", "OPTIONS", "TRACE", "POST"]
        )
        
        # Mount the retry adapter
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-Requested-With': 'XMLHttpRequest',
            'X-Tenant-ID': self.tenant
        })
        
        # Add API key if available
        if self.api_key:
            session.headers.update({'Authorization': f'Bearer {self.api_key}'})
        
        return session
    
    def set_tenant(self, tenant: str) -> None:
        """Set the current tenant for API requests.
        
        Args:
            tenant: Tenant identifier (e.g., 'company1', 'company2')
        """
        self.tenant = tenant
        self.session.headers.update({'X-Tenant-ID': tenant})
    
    def set_auth_token(self, token: str) -> None:
        """Set the authentication token for API requests.
        
        Args:
            token: JWT authentication token
        """
        self._auth_token = token
        self.session.headers.update({'Authorization': f'Bearer {token}'})
    
    def authenticate(self, username: str = None, password: str = None) -> Dict[str, Any]:
        """Authenticate with the API and store the auth token.
        
        Args:
            username: API username (default: from environment)
            password: API password (default: from environment)
            
        Returns:
            Dict containing the authentication response
        """
        username = username or os.getenv('API_USERNAME')
        password = password or os.getenv('API_PASSWORD')
        
        if not username or not password:
            raise ValueError("Username and password are required for authentication")
        
        auth_url = self._get_url('/auth/login')
        payload = {
            'username': username,
            'password': password
        }
        
        try:
            response = self._request('POST', auth_url, json=payload, auth_required=False)
            if 'token' in response:
                self.set_auth_token(response['token'])
            return response
        except APIError as e:
            self.logger.error(f"Authentication failed: {e}")
            raise
    
    def _get_url(self, path: str) -> str:
        """Construct a full URL from a path.
        
        Args:
            path: API endpoint path
            
        Returns:
            str: Full URL
        """
        return urljoin(self.base_url, path.lstrip('/'))
    
    def _request(self, method: str, url: str, params: Dict = None, json_data: Dict = None, 
                data: Dict = None, headers: Dict = None, files: Dict = None, 
                auth_required: bool = True, **kwargs) -> Union[Dict, str]:
        """Send an HTTP request and handle the response.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            url: Full URL to send the request to
            params: Query parameters
            json_data: JSON request body
            data: Form data
            headers: Additional request headers
            files: Files to upload
            auth_required: Whether authentication is required for this request
            **kwargs: Additional arguments to pass to requests.request()
            
        Returns:
            Union[Dict, str]: Parsed JSON response or raw response text
            
        Raises:
            APIError: If the request fails or returns an error status code
        """
        # Ensure we have a valid session
        if not self.session:
            self.session = self._create_session()
        
        # Update headers if provided
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)
        
        # Log the request
        self.logger.debug(f"{method} {url}")
        if params:
            self.logger.debug(f"Params: {params}")
        if json_data:
            self.logger.debug(f"Request JSON: {json.dumps(json_data, indent=2)}")
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                data=data,
                headers=request_headers,
                files=files,
                **kwargs
            )
            
            # Log the response
            self.logger.debug(f"Response status: {response.status_code}")
            
            # Handle error responses
            if not response.ok:
                error_msg = f"API request failed with status {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg = error_data.get('message', error_msg)
                    if 'errors' in error_data:
                        error_msg += f"\nErrors: {json.dumps(error_data['errors'], indent=2)}"
                except ValueError:
                    error_msg = f"{error_msg}: {response.text}"
                
                raise APIError(
                    message=error_msg,
                    status_code=response.status_code,
                    response=response
                )
            
            # Parse and return the response
            try:
                return response.json() if response.content else {}
            except ValueError:
                return response.text
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Request failed: {str(e)}"
            self.logger.error(error_msg)
            raise APIError(message=error_msg) from e
    
    # Convenience methods for common HTTP methods
    
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def get(self, path: str, params: Dict = None, headers: Dict = None, **kwargs) -> Union[Dict, str]:
        """Send a GET request."""
        url = self._get_url(path)
        return self._request('GET', url, params=params, headers=headers, **kwargs)
    
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def post(self, path: str, json_data: Dict = None, data: Dict = None, 
             headers: Dict = None, **kwargs) -> Union[Dict, str]:
        """Send a POST request."""
        url = self._get_url(path)
        return self._request('POST', url, json_data=json_data, data=data, headers=headers, **kwargs)
    
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def put(self, path: str, json_data: Dict = None, data: Dict = None, 
            headers: Dict = None, **kwargs) -> Union[Dict, str]:
        """Send a PUT request."""
        url = self._get_url(path)
        return self._request('PUT', url, json_data=json_data, data=data, headers=headers, **kwargs)
    
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def delete(self, path: str, json_data: Dict = None, data: Dict = None, 
               headers: Dict = None, **kwargs) -> Union[Dict, str]:
        """Send a DELETE request."""
        url = self._get_url(path)
        return self._request('DELETE', url, json_data=json_data, data=data, headers=headers, **kwargs)
    
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def patch(self, path: str, json_data: Dict = None, data: Dict = None, 
              headers: Dict = None, **kwargs) -> Union[Dict, str]:
        """Send a PATCH request."""
        url = self._get_url(path)
        return self._request('PATCH', url, json_data=json_data, data=data, headers=headers, **kwargs)
    
    # Helper methods for common operations
    
    def get_list(self, path: str, params: Dict = None, **kwargs) -> Tuple[List[Dict], Dict]:
        """Get a list of items with pagination support.
        
        Args:
            path: API endpoint path
            params: Query parameters (page, page_size, filters, etc.)
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            Tuple of (items, pagination_metadata)
        """
        response = self.get(path, params=params, **kwargs)
        return response.get('data', []), response.get('pagination', {})
    
    def get_by_id(self, path: str, item_id: str, **kwargs) -> Dict:
        """Get a single item by ID.
        
        Args:
            path: Base API endpoint path (without ID)
            item_id: ID of the item to retrieve
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            Dict containing the item data
        """
        return self.get(f"{path.rstrip('/')}/{item_id}", **kwargs)
    
    def create(self, path: str, data: Dict, **kwargs) -> Dict:
        """Create a new item.
        
        Args:
            path: API endpoint path
            data: Item data to create
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            Dict containing the created item data
        """
        return self.post(path, json_data=data, **kwargs)
    
    def update(self, path: str, item_id: str, data: Dict, **kwargs) -> Dict:
        """Update an existing item.
        
        Args:
            path: Base API endpoint path (without ID)
            item_id: ID of the item to update
            data: Updated item data
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            Dict containing the updated item data
        """
        return self.put(f"{path.rstrip('/')}/{item_id}", json_data=data, **kwargs)
    
    def delete_item(self, path: str, item_id: str, **kwargs) -> bool:
        """Delete an item by ID.
        
        Args:
            path: Base API endpoint path (without ID)
            item_id: ID of the item to delete
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            bool: True if deletion was successful
        """
        self.delete(f"{path.rstrip('/')}/{item_id}", **kwargs)
        return True
    
    def upload_file(self, path: str, file_path: str, field_name: str = 'file', 
                   extra_data: Dict = None, **kwargs) -> Dict:
        """Upload a file to the API.
        
        Args:
            path: API endpoint path for file upload
            file_path: Path to the file to upload
            field_name: Field name for the file in the form data
            extra_data: Additional form data to include
            **kwargs: Additional arguments to pass to the request
            
        Returns:
            Dict containing the upload response
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        files = {
            field_name: (os.path.basename(file_path), open(file_path, 'rb'))
        }
        
        if extra_data:
            files.update(extra_data)
        
        return self.post(path, files=files, **kwargs)
