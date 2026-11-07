"""
Module: network_framing/socket_reader.py
Mục đích: Cung cấp các hàm đọc byte chính xác từ TCP socket (chống dính gói và xé gói).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Socket kết nối TCP đang hoạt động: (sock: socket.socket)
    + Số lượng byte chính xác cần đọc: (num_bytes: int)
    + Ký tự chặn phân tách: (delimiter: bytes = b"|")
- Đầu ra (Output):
    + `recv_exact(sock, num_bytes) -> bytes`: Trả về đúng `num_bytes` dữ liệu nhị phân hoặc None nếu mất kết nối.
    + `recv_until_pipe(sock, delimiter) -> str`: Trả về chuỗi ký tự UTF-8 trước ký tự delimiter.
"""

