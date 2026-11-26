"""
Module: network_framing/protocol_packer.py
Mục đích: Đóng gói dữ liệu ứng dụng thành luồng byte TCP có khung (Framing) phân tách bằng ký tự pipe '|'.

Thư viện cần dùng (Imports):
- Built-in string/bytes

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `pack_peer_handshake(my_name: str, my_tcp_port: int) -> bytes`
  - Trả về bytes: b"PEER|<name>|<tcp_port>|"
• `pack_chat_message(text: str) -> bytes`
  - Trả về bytes: b"MSG|<length>|<utf-8 text>"
• `pack_file_header(filename: str, file_size: int) -> bytes`
  - Trả về bytes: b"FILE|<filename>|<file_size>|"
• `pack_bye_message() -> bytes`
  - Trả về bytes: b"BYE|"
"""
