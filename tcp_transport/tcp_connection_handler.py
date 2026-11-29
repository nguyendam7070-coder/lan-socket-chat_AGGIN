"""
Module: tcp_transport/tcp_connection_handler.py
Mục đích: Quản lý luồng TCP Receiver Thread đọc dữ liệu từ một socket cụ thể.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Socket kết nối của peer: (sock: socket.socket)
    + Thông tin định danh: (peer_id: str, peer_name: str)
    + Bộ giải mã từ `network_framing/socket_reader.py`.
- Đầu ra (Output):
    + Phân phối sự kiện nhận dữ liệu về Tầng Logic:
        * Tin nhắn chat: `on_message_received(peer_id, text)`
        * Bắt đầu nhận file: `on_file_incoming(peer_id, filename, file_size)`
        * Tín hiệu đóng phiên: `on_peer_bye(peer_id)`
        * Mất kết nối đột ngột: `on_peer_disconnected(peer_id)`
"""

import socket
import threading
import logging

from typing import Callable, Dict, Any, Optional

try:
    from network_framing.socket_reader import recv_exact, recv_until_pipe
except ImportError:
    recv_exact = None
    recv_until_pipe = None


logger = logging.getLogger("TCPConnectionHandler")

def on_message_received(
        peer_id: str,
        text: str,
        peer_name: Optional[str] = None
) -> None:
    """Ghi log sự kiện nhận tin nhắn văn bản từ peer (hiển thị tên kèm peer_id nếu có)."""
    display_name = peer_name or peer_id
    logger.info(f"[Message] Nhận tin nhắn từ {f'{peer_name} ({peer_id})' if peer_name else peer_id}: {text}")


def on_file_incoming(
        peer_id: str,
        filename: str, 
        file_size: int,
        peer_name: Optional[str] = None
) -> None:
    """Ghi log sự kiện có peer gửi tệp tin tới kèm tên file và dung lượng (bytes)."""
    display_name = peer_name or peer_id
    logger.info(f"[File] {f'{peer_name} ({peer_id})' if peer_name else peer_id} gửi file '{filename}' ({file_size} bytes)")


def on_peer_bye(
        peer_id: str,
        peer_name: Optional[str] = None
) -> None:
    """Ghi log khi peer chủ động gửi tín hiệu BYE kết thúc phiên trò chuyện."""

    display_name = peer_name or peer_id
    logger.info(f"[Bye] {f'{peer_name} ({peer_id})' if peer_name else peer_id} đã rời phiên chat.")


def on_peer_disconnected(
        peer_id: str,
        peer_name: Optional[str] = None
) -> None:
    """Ghi log cảnh báo khi kết nối TCP với peer bị ngắt đột ngột."""
    display_name = peer_name or peer_id
    logger.warning(f"[Disconnect] Mất kết nối với {f'{peer_name} ({peer_id})' if peer_name else peer_id}")

    