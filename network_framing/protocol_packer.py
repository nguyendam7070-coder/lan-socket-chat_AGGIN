"""
Module: network_framing/protocol_packer.py
Mục đích: Đóng gói dữ liệu ứng dụng thành luồng byte TCP có khung (Framing).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Dữ liệu từ Tầng Logic / Giao diện người dùng:
        * Handshake: (my_name: str, my_tcp_port: int)
        * Tin nhắn chat: (text: str)
        * Header file: (filename: str, file_size: int)
        * Lệnh rời phiên: (không tham số)
- Đầu ra (Output):
    + Luồng byte chuẩn giao thức phân tách bằng ký tự pipe '|' gửi ra TCP Socket:
        * `pack_peer_handshake(...) -> bytes` (b"PEER|<name>|<tcp_port>|")
        * `pack_chat_message(...) -> bytes` (b"MSG|<length>|<utf-8 text>")
        * `pack_file_header(...) -> bytes` (b"FILE|<filename>|<file_size>|")
        * `pack_bye_message() -> bytes` (b"BYE|")
"""

