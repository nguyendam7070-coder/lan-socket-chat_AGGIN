"""
Module: tcp_transport/__init__.py
Mô tả: Package init cho tầng hạ tầng kết nối và vận chuyển TCP Socket.
"""

from .tcp_client import connect_to_peer

from .tcp_connection_handler import(
    on_message_received,
    on_file_incoming,
    on_peer_bye,
    on_peer_disconnected
)

from .tcp_server import(
    start_tcp_server,
    stop_tcp_server
)

__all__ = [
    "start_tcp_server",
    "stop_tcp_server",


    "connect_to_peer",


    "on_message_received",
    "on_file_incoming",
    "on_peer_bye",
    "on_peer_disconnected"
]
