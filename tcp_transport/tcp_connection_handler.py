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

