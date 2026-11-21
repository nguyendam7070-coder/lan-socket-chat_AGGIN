"""
Module: core_common/__init__.py
Mô tả: Package init cho tầng dữ liệu và cấu hình dùng chung.
"""

from .constants import (
    UDP_PORT,
    BROADCAST_INTERVAL,
    CHUNK_SIZE,
    PEER_TIMEOUT,
    DOWNLOAD_DIR,
)

from .models import(
    Peer,
    ChatMessage,
)

from .utils import (
    get_all_local_ips,
    ensure_download_dir,
    format_file_size,
)

__all__ = [
    # Constants
    "UDP_PORT",
    "BROADCAST_INTERVAL",
    "CHUNK_SIZE",
    "PEER_TIMEOUT",
    "DOWNLOAD_DIR",
    # Models
    "Peer",
    "ChatMessage",
    # Utils
    "get_all_local_ips",
    "ensure_download_dir",
    "format_file_size",
]