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
import socket
from typing import Optional

def recv_exact(sock:socket.socket, num_bytes: int) -> Optional[bytes]:
    """Đọc đủ chính xác num_bytes từ TCP socket (lặp recv phần còn thiếu) để chống dính/xé gói; trả None nếu mất kết nối."""
    buffer = bytearray()
    """ Nếu như số byte đợi trong buffer < số bytes cần đọc trong num_byte
    thì gọi lại hàm sock.recv(số byte cần đọc) để nhận tối đa số bytes còn thiếu,
    chống dính gói (không để là num_bytes vì sẽ dính byte của gói dữ liệu sau) """
    while len(buffer) < num_bytes: 
        remaining = num_bytes - len(buffer)
        chunk = sock.recv(remaining)
        if not chunk:
            """ socket đóng (bên gửi đóng) trước khi đọc thì trả về none"""
            return None
        buffer.extend(chunk) # thêm số bytes thiếu vào buffer
    return bytes(buffer)

def recv_until_pipe(sock: socket.socket, delimiter: bytes = b"|") -> Optional[str]:
    """ Mục đích: phân tách từng thành phần trong header của tcp, chống dính gói (
    đọc nhầm dữ liệu của các phần sau được ngăn cách bởi |)"""
    """ đọc từng byte từ socket đến khi gặp | thì dừng lại, sau đó trả
    về chuỗi UTF-8 (tức những phần trước dấu phân tách) hoặc None nếu như
    bị mất kết nối"""
    buffer = bytearray()
    while True:
        byte = sock.recv(1)
        if not byte:
            return None
        if byte == delimiter:
            break
        buffer.extend(byte)
    return buffer.decode("utf-8")
