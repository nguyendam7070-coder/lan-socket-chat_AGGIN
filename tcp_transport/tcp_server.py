"""
Module: tcp_transport/tcp_server.py
Mục đích: Mở server socket lắng nghe kết nối TCP từ các bạn bè trong mạng LAN.

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `start_tcp_server(my_tcp_port: int, on_incoming_connection: Callable[[socket.socket, str, int], None], bind_ip: str = "0.0.0.0") -> Optional[socket.socket]`
  - Khởi tạo socket TCP, gán cổng my_tcp_port, bật SO_REUSEADDR, listen(5) và kích hoạt luồng _tcp_acceptor_loop.
• `_tcp_acceptor_loop(server_sock: socket.socket, on_incoming_connection: Callable) -> None`
  - Luồng TCP Acceptor Thread liên tục gọi sock.accept(), bóc tách (client_ip, client_port) và gọi on_incoming_connection.
• `stop_tcp_server(server_sock: Optional[socket.socket]) -> None`
  - Đóng server socket an toàn khi ứng dụng thoát hoặc tắt máy.
"""
