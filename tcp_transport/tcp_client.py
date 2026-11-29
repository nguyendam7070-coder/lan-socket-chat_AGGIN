"""
Module: tcp_transport/tcp_client.py
Mục đích: Khởi tạo kết nối TCP chủ động từ máy mình đến máy đối tác.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin đối tác cần kết nối: (target_ip: str, target_port: int)
    + Thời gian chờ tối đa (timeout: float = 3.0s).
- Đầu ra (Output):
    + `connect_to_peer(target_ip, target_port) -> socket.socket`:
        * Trả về TCP Socket đã kết nối thành công, hoặc sinh ngoại lệ lỗi nếu đối tác offline.
"""



import socket
import logging
from typing import Optional

try:
    from network_framing.protocol_packer import pack_peer_handshake
except ImportError:
    pack_peer_handshake = None

def connect_to_peer(
        target_ip: str,
        target_port: int,
        timeout: float = 3.0,
        ) -> Optional[socket.socket]:
    """Mở kết nối TCP tới ip:port của peer trong giới hạn timeout, sau đó bỏ timeout (`None`) để truyền nhận liên tục; trả None nếu thất bại."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((target_ip, target_port))

        sock.settimeout(None)
        return sock


        '''
        Báo lỗi cho các trường hợp:
            - timeout: Lỗi timeout
            -Connection Refused: Lỗi từ chối kết nối
            -Os: Lỗi hệ điều hành
        '''
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        return None
    