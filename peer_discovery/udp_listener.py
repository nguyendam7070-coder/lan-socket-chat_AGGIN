"""
Module: peer_discovery/udp_listener.py
Mục đích: Lắng nghe cổng UDP 9999 để phát hiện bạn bè trong mạng LAN.

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`, `core_common.constants`, `core_common.utils`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `create_listener_socket(udp_port: int = 9999) -> socket.socket`
  - Tạo socket UDP bind cổng 9999 trên "0.0.0.0", bật SO_REUSEADDR và SO_BROADCAST.
• `parse_udp_packet(data_bytes, sender_addr, local_ips, my_tcp_port) -> Optional[Tuple[str, str, int, str]]`
  - Phân tích gói tin UDP, kiểm tra định dạng HELLO và lọc bỏ các gói tin do chính máy mình phát ra.
• `start_udp_listener(on_peer_hello: Callable[[str, str, int, str], None], my_tcp_port: int, udp_port=9999) -> Tuple[socket.socket, threading.Thread, threading.Event]`
  - Khởi chạy luồng nền lắng nghe gói tin UDP và kích hoạt callback on_peer_hello.
• `stop_udp_listener(sock: socket.socket, stop_event: threading.Event) -> None`
  - Dừng luồng lắng nghe và giải phóng socket cổng 9999.
"""
