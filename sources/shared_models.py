# shared_models.py
import os
import time

UDP_PORT = 9999
BROADCAST_INTERVAL = 3.0
PEER_TIMEOUT = 10.0
CHUNK_SIZE = 65536
DOWNLOAD_DIR = "downloads"


class Peer:
    def __init__(self, name: str, ip: str, tcp_port: int, status: str = "online"):
        """Khởi tạo đối tượng Peer với tên, IP, cổng TCP, trạng thái và mốc thời gian last_seen hiện tại."""
        self.name = name
        self.ip = ip
        self.tcp_port = int(tcp_port)
        self.status = status
        self.last_seen = time.time()

    @property
    def peer_id(self) -> str:
        """Khóa định danh duy nhất cho mỗi Peer."""
        return f"{self.ip}:{self.tcp_port}"

    def is_expired(self, timeout: float = PEER_TIMEOUT) -> bool:
        """Kiểm tra xem người dùng này đã im lặng quá 10 giây chưa (Mục 3.1)."""
        elapsed = time.time() - self.last_seen
        return elapsed > timeout

    def touch(self, name: str, status: str):
        """Cập nhật lại thời gian vừa nhìn thấy (last_seen) khi nhận được gói HELLO mới."""
        self.name = name
        self.status = status
        self.last_seen = time.time()


class ChatMessage:
    def __init__(self, sender_name: str, text: str, is_me: bool = False):
        """Khởi tạo đối tượng ChatMessage gồm người gửi, nội dung, cờ is_me và thời gian HH:MM:SS."""
        self.sender_name = sender_name
        self.text = text
        self.is_me = is_me
        self.timestamp = time.strftime("%H:%M:%S")

    def format_line(self) -> str:
        """Định dạng hiển thị chuẩn theo Mục 4.2 trong PDF của thầy:"""
        return f"[{self.sender_name}] {self.text}"


def ensure_download_dir() -> str:
    """Đảm bảo thư mục 'downloads/' luôn tồn tại trước khi lưu file nhận được."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    return DOWNLOAD_DIR


def format_file_size(size_in_bytes: int) -> str:
    """Đổi kích thước byte sang dạng dễ đọc (B, KB, MB) giống ví dụ đề bài: (2.4 MB)."""
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    else:
        return f"{size_in_bytes / (1024 * 1024):.1f} MB"
