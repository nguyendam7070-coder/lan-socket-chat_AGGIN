"""
Module: network_framing/protocol_parser.py
Mục đích: Phân tích header và cấu trúc lệnh từ dữ liệu nhận qua socket.

Thư viện cần dùng (Imports):
- `typing.Tuple`, `typing.Optional`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `parse_frame_type(frame_type_str: str) -> str`
  - Chuẩn hóa loại bản tin: "MSG", "FILE", "PEER", "BYE" hoặc "UNKNOWN".
• `parse_peer_payload(payload_str: str) -> Optional[Tuple[str, int]]`
  - Bóc tách (peer_name, peer_tcp_port) từ payload của gói tin PEER.
• `parse_file_header_payload(payload_str: str) -> Optional[Tuple[str, int]]`
  - Bóc tách (filename, file_size) từ payload của gói tin FILE.
• `parse_msg_length(length_str: str) -> Optional[int]`
  - Chuyển đổi chuỗi độ dài payload MSG thành số nguyên int.
"""
import socket
from typing import Any, Optional, Tuple

from network_framing.socket_reader import recv_until_pipe


def parse_next_frame(sock: socket.socket) -> Optional[Tuple[str, Any]]:
    """
    Đọc phần header của gói tin tiếp theo trên socket.
    Trả về:
        - ("PEER", (name, port))
        - ("MSG", length)
        - ("FILE", (filename, file_size))
        - ("BYE", None)
        - None nếu mất kết nối (hoặc header không hợp lệ)
    """
    frame_type = recv_until_pipe(sock)
    if frame_type is None:
        return None

    if frame_type == "PEER":
        name = recv_until_pipe(sock)
        port_str = recv_until_pipe(sock)
        if name is None or port_str is None:
            return None
        try:
            return ("PEER", (name, int(port_str)))
        except ValueError:
            return None

    if frame_type == "MSG":
        length_str = recv_until_pipe(sock)
        if length_str is None:
            return None
        try:
            return ("MSG", int(length_str))
        except ValueError:
            return None

    if frame_type == "FILE":
        filename = recv_until_pipe(sock)
        size_str = recv_until_pipe(sock)
        if filename is None or size_str is None:
            return None
        try:
            return ("FILE", (filename, int(size_str)))
        except ValueError:
            return None

    if frame_type == "BYE":
        return ("BYE", None)

    return None
