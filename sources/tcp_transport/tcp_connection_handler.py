# tcp_transport/tcp_connection_handler.py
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
    display_name = peer_name or peer_id
    logger.info(f"[Message] Nhận tin nhắn từ {f'{peer_name} ({peer_id})' if peer_name else peer_id}: {text}")


def on_file_incoming(
        peer_id: str,
        filename: str, 
        file_size: int,
        peer_name: Optional[str] = None
) -> None:
    display_name = peer_name or peer_id
    logger.info(f"[File] {f'{peer_name} ({peer_id})' if peer_name else peer_id} gửi file '{filename}' ({file_size} bytes)")


def on_peer_bye(
        peer_id: str,
        peer_name: Optional[str] = None
) -> None:

    display_name = peer_name or peer_id
    logger.info(f"[Bye] {f'{peer_name} ({peer_id})' if peer_name else peer_id} đã rời phiên chat.")


def on_peer_disconnected(
        peer_id: str,
        peer_name: Optional[str] = None
) -> None:
    display_name = peer_name or peer_id
    logger.warning(f"[Disconnect] Mất kết nối với {f'{peer_name} ({peer_id})' if peer_name else peer_id}")


