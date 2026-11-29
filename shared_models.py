# ==============================================================================
# FILE DÙNG CHUNG: shared_models.py
# ==============================================================================
# MỤC ĐÍCH CỦA FILE NÀY:
# File này đóng vai trò là "Bản hợp đồng chung" giữa 3 thành viên A, B, C.
# Cả 3 thành viên đều import các hằng số (Port, Timeout) và class Peer từ đây
# để đảm bảo mọi người dùng chung một chuẩn dữ liệu, không bị lệch tên biến.
# ==============================================================================

import os
import time

# ------------------------------------------------------------------------------
# 1. CÁC HẰNG SỐ CẤU HÌNH THEO ĐÚNG ĐỀ BÀI CỦA THẦY
# ------------------------------------------------------------------------------
UDP_PORT = 9999              # Cổng UDP cố định để phát và nghe tín hiệu HELLO (Mục 3.1)
BROADCAST_INTERVAL = 3.0     # Cứ 3 giây phát tín hiệu hiện diện 1 lần (Mục 3.1)
PEER_TIMEOUT = 10.0          # Quá 10 giây không nghe thấy -> xóa khỏi danh sách Online (Mục 3.1)
CHUNK_SIZE = 65536           # Đọc/Gửi file theo từng cục 64KB (65536 bytes) để không tràn RAM
DOWNLOAD_DIR = "downloads"   # Thư mục lưu file nhận được (Mục 3.4)


# ------------------------------------------------------------------------------
# 2. CLASS PEER: Đại diện cho một người dùng đang Online trên mạng LAN
# ------------------------------------------------------------------------------
class Peer:
    """
    Mỗi khi nghe thấy bản tin UDP: HELLO|<name>|<tcp_port>|<status>
    chúng ta sẽ tạo hoặc cập nhật một đối tượng Peer này.
    """
    def __init__(self, name: str, ip: str, tcp_port: int, status: str = "online"):
        """Khởi tạo đối tượng Peer với tên, IP, cổng TCP, trạng thái và mốc thời gian last_seen hiện tại."""
        self.name = name                  # Tên người dùng (VD: "Minh")
        self.ip = ip                      # Địa chỉ IP (VD: "192.168.1.12" hoặc "127.0.0.1")
        self.tcp_port = int(tcp_port)     # Cổng TCP lắng nghe của người đó (VD: 5001)
        self.status = status              # Trạng thái: "online" hoặc "away"
        self.last_seen = time.time()      # Thời điểm cuối cùng nhận được gói HELLO (tính bằng giây)

    @property
    def peer_id(self) -> str:
        """
        Khóa định danh duy nhất cho mỗi Peer.
        Ta ghép cả IP và cổng TCP (VD: "127.0.0.1:5001") để khi test nhiều cửa sổ
        trên cùng 1 máy tính (cùng IP 127.0.0.1 nhưng khác cổng TCP) vẫn phân biệt được!
        """
        return f"{self.ip}:{self.tcp_port}"

    def is_expired(self, timeout: float = PEER_TIMEOUT) -> bool:
        """
        Kiểm tra xem người dùng này đã im lặng quá 10 giây chưa (Mục 3.1).
        Trả về True nếu đã quá hạn (cần xóa khỏi danh sách Online).
        """
        elapsed = time.time() - self.last_seen
        return elapsed > timeout

    def touch(self, name: str, status: str):
        """
        Cập nhật lại thời gian vừa nhìn thấy (last_seen) khi nhận được gói HELLO mới.
        """
        self.name = name
        self.status = status
        self.last_seen = time.time()


# ------------------------------------------------------------------------------
# 3. CLASS CHAT MESSAGE: Lưu trữ một tin nhắn trong lịch sử trò chuyện
# ------------------------------------------------------------------------------
class ChatMessage:
    def __init__(self, sender_name: str, text: str, is_me: bool = False):
        """Khởi tạo đối tượng ChatMessage gồm người gửi, nội dung, cờ is_me và thời gian HH:MM:SS."""
        self.sender_name = sender_name    # Tên người gửi
        self.text = text                  # Nội dung tin nhắn
        self.is_me = is_me                # True nếu do chính mình gửi, False nếu nhận từ bạn
        self.timestamp = time.strftime("%H:%M:%S")

    def format_line(self) -> str:
        """
        Định dạng hiển thị chuẩn theo Mục 4.2 trong PDF của thầy:
        Ví dụ: [Quan] Hi Minh, are you ready for the demo?
        """
        return f"[{self.sender_name}] {self.text}"


# ------------------------------------------------------------------------------
# 4. HÀM TIỆN ÍCH DÙNG CHUNG
# ------------------------------------------------------------------------------
def ensure_download_dir() -> str:
    """
    Đảm bảo thư mục 'downloads/' luôn tồn tại trước khi lưu file nhận được.
    """
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    return DOWNLOAD_DIR


def format_file_size(size_in_bytes: int) -> str:
    """
    Đổi kích thước byte sang dạng dễ đọc (B, KB, MB) giống ví dụ đề bài: (2.4 MB).
    """
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    else:
        return f"{size_in_bytes / (1024 * 1024):.1f} MB"
