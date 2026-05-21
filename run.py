#!/usr/bin/env python3
"""开发服务器启动脚本"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=9090,
        reload=False,
        log_level="info",
    )
