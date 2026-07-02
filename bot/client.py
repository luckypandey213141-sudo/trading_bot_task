import time
import hmac
import hashlib
from typing import Optional
import requests
from urllib.parse import urlencode
from bot.logging_config import logger

class BinanceAPIError(Exception):
    """Exception raised for errors returned by the Binance API."""
    def __init__(self, message: str, code: int = -1, response: Optional[requests.Response] = None):
        super().__init__(message)
        self.code = code
        self.response = response

class BinanceNetworkError(Exception):
    """Exception raised for network connectivity and timeout issues."""
    pass

class BinanceClient:
    """HTTP Client for interacting with the Binance Futures Testnet API."""
    def __init__(self, api_key: str = None, api_secret: str = None, base_url: str = "https://testnet.binancefuture.com"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip('/')
        self.time_offset = 0
        
    def sync_time(self) -> None:
        """Syncs the local client's time offset with the Binance Futures Server."""
        url = f"{self.base_url}/fapi/v1/time"
        try:
            logger.debug(f"Synchronizing server time with {url}...")
            start_time = time.time()
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            server_time = data["serverTime"]
            local_time = int(time.time() * 1000)
            self.time_offset = server_time - local_time
            logger.debug(
                f"Time sync successful. Offset: {self.time_offset} ms "
                f"(Server: {server_time}, Local: {local_time})"
            )
        except Exception as e:
            logger.warning(f"Failed to sync server time: {e}. Defaulting to local clock.")
            self.time_offset = 0

    def get_timestamp(self) -> int:
        """Returns the synchronized millisecond timestamp."""
        return int(time.time() * 1000) + self.time_offset

    def _sign(self, query_string: str) -> str:
        """Generates HMAC-SHA256 signature for a query string using the API Secret."""
        if not self.api_secret:
            raise ValueError("API Secret is required for signing requests.")
        return hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def request(self, method: str, path: str, params: dict = None, signed: bool = False) -> dict:
        """Executes an HTTP request to the Binance Futures Testnet."""
        url = f"{self.base_url}{path}"
        if params is None:
            params = {}
            
        # Filter out None values
        params = {k: v for k, v in params.items() if v is not None}
            
        headers = {
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        if signed:
            if not self.api_key or not self.api_secret:
                raise ValueError("API Key and Secret must be configured for signed endpoints.")
            headers["X-MBX-APIKEY"] = self.api_key
            params["timestamp"] = self.get_timestamp()
            # Generate sorted/ordered query string for signature
            query_string = urlencode(params)
            params["signature"] = self._sign(query_string)
            
        # Obfuscate API key in debug logs
        logged_headers = headers.copy()
        if "X-MBX-APIKEY" in logged_headers:
            logged_headers["X-MBX-APIKEY"] = "********"
            
        logger.debug(f"API Request: {method} {url} - Params: {params} - Headers: {logged_headers}")
        
        try:
            start_time = time.time()
            if method.upper() == "GET":
                response = requests.get(url, params=params, headers=headers, timeout=15)
            elif method.upper() == "POST":
                # Send parameters in request body as form urlencoded
                response = requests.post(url, data=params, headers=headers, timeout=15)
            elif method.upper() == "DELETE":
                response = requests.delete(url, data=params, headers=headers, timeout=15)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            duration = (time.time() - start_time) * 1000
            logger.debug(f"API Response: Status {response.status_code} in {duration:.1f}ms - Content: {response.text}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.HTTPError as he:
            try:
                error_data = he.response.json()
                logger.error(f"Binance API Error: Code {error_data.get('code')}, Message: {error_data.get('msg')}")
                raise BinanceAPIError(
                    error_data.get('msg', 'Unknown API Error'),
                    code=error_data.get('code', -1),
                    response=he.response
                )
            except Exception:
                logger.error(f"HTTP Error: {he.response.status_code} - {he.response.text}")
                raise BinanceAPIError(
                    f"HTTP Error {he.response.status_code}: {he.response.text}",
                    code=he.response.status_code,
                    response=he.response
                )
        except requests.exceptions.RequestException as re:
            logger.error(f"Network error during API request: {re}")
            raise BinanceNetworkError(f"Network connection failed: {re}")
