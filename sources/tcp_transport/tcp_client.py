# tcp_transport/tcp_client.py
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
    
