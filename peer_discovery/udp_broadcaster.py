"""
Module: peer_discovery/udp_broadcaster.py
Mục đích: Phát bản tin hiện diện định kỳ (3s) ra mạng LAN cổng UDP 9999.

Thư viện cần dùng (Imports):
- `socket`, `time`, `threading`, `logging`, `typing`, `core_common.constants`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `create_broadcast_socket() -> socket.socket`
  - Tạo socket UDP cấu hình SOCK_DGRAM và bật SO_BROADCAST.
• `broadcast_once(sock, my_name: str, my_tcp_port: int, status: str, udp_port: int = 9999, broadcast_ip: str = "<broadcast>") -> None`
  - Đóng gói và phát đi 1 bản tin HELLO|<name>|<tcp_port>|<status> ra mạng LAN.
• `start_udp_broadcaster(my_name, my_tcp_port, get_status_callback, udp_port=9999, interval=3.0) -> Tuple[threading.Thread, threading.Event]`
  - Khởi tạo luồng ngầm phát định kỳ 3.0s một lần.
• `stop_udp_broadcaster(stop_event: threading.Event) -> None`
  - Đặt cờ dừng luồng broadcaster an toàn.
"""
