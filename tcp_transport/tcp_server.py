"""
Module: tcp_transport/tcp_server.py
Mục đích: Mở server socket lắng nghe kết nối TCP từ các bạn bè trong mạng LAN.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Cổng TCP của máy: (my_tcp_port: int)
    + Callbacks xử lý sự kiện: (on_incoming_connection: Callable)
- Đầu ra (Output):
    + Luồng TCP Acceptor Thread chấp nhận kết nối (`sock.accept()`) và kích hoạt:
        * Đối tượng socket mới: `client_sock: socket.socket`
        * Địa chỉ máy kết nối: `(client_ip: str, client_port: int)`
        * Gọi `on_incoming_connection` chuyển giao cho `tcp_connection_handler.py`.
"""

