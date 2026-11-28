"""
Module: network_framing/protocol_packer.py
Mục đích: Đóng gói dữ liệu ứng dụng thành luồng byte TCP có khung (Framing) phân tách bằng ký tự pipe '|'.

Thư viện cần dùng (Imports):
- Built-in string/bytes

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `pack_peer_handshake(my_name: str, my_tcp_port: int) -> bytes`
  - Trả về bytes: b"PEER|<name>|<tcp_port>|"
• `pack_chat_message(text: str) -> bytes`
  - Trả về bytes: b"MSG|<length>|<utf-8 text>"
• `pack_file_header(filename: str, file_size: int) -> bytes`
  - Trả về bytes: b"FILE|<filename>|<file_size>|"
• `pack_bye_message() -> bytes`
  - Trả về bytes: b"BYE|"
"""
def _safe_utf8(text: str) -> bytes:
    """Chuẩn hóa cặp surrogate UTF-16 (nếu có từ bộ gõ Windows) trước khi mã hóa UTF-8."""
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        text = text.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    return text.encode("utf-8")


def pack_peer_handshake(my_name: str, my_tcp_port: int) -> bytes:
    """Đóng gói bản tin định danh khi mới kết nối TCP."""
    return _safe_utf8(f"PEER|{my_name}|{my_tcp_port}|")


def pack_chat_message(text: str) -> bytes:
    """Đóng gói tin nhắn chat kèm độ dài byte UTF-8 để chống dính/xé gói."""
    payload = _safe_utf8(text)
    return f"MSG|{len(payload)}|".encode("utf-8") + payload


def pack_file_header(filename: str, file_size: int) -> bytes:
    """Đóng gói phần header báo tên và kích thước file trước khi gửi dữ liệu thô."""
    return _safe_utf8(f"FILE|{filename}|{file_size}|")


def pack_bye_message() -> bytes:
    """Đóng gói bản tin thông báo đóng phiên chat."""
    return b"BYE|"