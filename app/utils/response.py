"""统一响应格式"""
from typing import Any

def success_response(data: Any = None, message: str = "success") -> dict:
    return {"success": True, "data": data, "message": message}

def error_response(message: str = "error", data: Any = None) -> dict:
    return {"success": False, "data": data, "message": message}
