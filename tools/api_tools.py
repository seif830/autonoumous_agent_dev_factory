import requests
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("APITools")

def call_external_api(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    json_data: Optional[Dict[str, Any]] = None,
    timeout_seconds: int = 15
) -> Dict[str, Any]:
    """
    General outbound utility tool to allow agents to fetch APIs or invoke endpoints.
    """
    logger.info(f"API Tool invoking {method} {url}")
    
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=json_data,
            timeout=timeout_seconds
        )
        
        # Determine if JSON response or text response
        try:
            body = response.json()
        except ValueError:
            body = response.text

        return {
            "status_code": response.status_code,
            "success": 200 <= response.status_code < 300,
            "body": body,
            "headers": dict(response.headers)
        }
        
    except requests.exceptions.Timeout:
        logger.error(f"API request timed out: {url}")
        return {
            "status_code": 408,
            "success": False,
            "body": "TIMEOUT: The external endpoint did not respond in time.",
            "headers": {}
        }
    except Exception as e:
        logger.error(f"Failed to perform API request: {str(e)}")
        return {
            "status_code": 500,
            "success": False,
            "body": f"EXCEPTION: {str(e)}",
            "headers": {}
        }
