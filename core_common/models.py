"""
Module: core_common/models.py
Mục đích: Định nghĩa các cấu trúc dữ liệu thực thể chính (Entities).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin người dùng từ gói tin UDP / TCP Handshake:
        * Peer: (name: str, ip: str, tcp_port: int, status: str)
    + Dữ liệu chat từ UI hoặc Socket:
        * ChatMessage: (sender_name: str, text: str, is_me: bool)
- Đầu ra (Output):
    + Trả về đối tượng `Peer` với các phương thức/thuộc tính:
        * `peer_id` (str: "ip:port")
        * `is_expired(timeout: float) -> bool`
        * `touch(name: str, status: str) -> None`
    + Trả về đối tượng `ChatMessage` với phương thức:
        * `format_line() -> str` (VD: "[Quan] Hello world")
"""

