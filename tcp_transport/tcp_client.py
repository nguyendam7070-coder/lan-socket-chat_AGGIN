"""
Module: tcp_transport/tcp_client.py
Mục đích: Khởi tạo kết nối TCP chủ động từ máy mình đến máy đối tác.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin đối tác cần kết nối: (target_ip: str, target_port: int)
    + Thời gian chờ tối đa (timeout: float = 3.0s).
- Đầu ra (Output):
    + `connect_to_peer(target_ip, target_port) -> socket.socket`:
        * Trả về TCP Socket đã kết nối thành công, hoặc sinh ngoại lệ lỗi nếu đối tác offline.
"""

