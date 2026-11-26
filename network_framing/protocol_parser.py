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
