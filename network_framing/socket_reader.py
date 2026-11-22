"""
Module: network_framing/socket_reader.py
Mục đích: Cung cấp các hàm đọc byte chính xác từ TCP socket (chống dính gói và xé gói).

Thư viện cần dùng (Imports):
- `socket`, `typing.Optional`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `recv_exact(sock: socket.socket, num_bytes: int) -> Optional[bytes]`
  - Trả về đúng num_bytes dữ liệu nhị phân hoặc None nếu mất kết nối.
• `recv_until_pipe(sock: socket.socket, delimiter: bytes = b"|", max_len: int = 1024) -> Optional[str]`
  - Trả về chuỗi ký tự UTF-8 trước ký tự delimiter (mặc định b"|") hoặc None nếu mất kết nối.
"""
