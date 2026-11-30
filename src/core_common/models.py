# core_common/models.py
import time
from typing import Optional

try:
    from core_common.constants import PEER_TIMEOUT
except ImportError:
    try:
        from .constants import PEER_TIMEOUT
    except ImportError:
        PEER_TIMEOUT = 10.0


class Peer:
    def __init__(
        self,
        name: str = "",
        ip: str = "", 
        tcp_port: int = 0,
        status: str = "online",
        last_seen: Optional[float] = None
    ) -> None:
        """Khởi tạo thực thể Peer đại diện cho một người dùng LAN (tên, IP, cổng TCP, trạng thái, mốc last_seen)."""
        self.name = name
        self.ip = ip
        self.tcp_port = int(tcp_port)
        self.status = status
        # Thời điểm nhìn thấy gói tin lần cuối (timestamp giây)
        self.last_seen: float = last_seen if last_seen is not None else time.time()

    #Định danh duy nhất của Peer trên toàn mạng LAN, ghép bằng cụm IP:TCP_Port.
    @property
    def peer_id(self) -> str:
        """Trả về mã định danh duy nhất `ip:tcp_port` để phân biệt peer kể cả khi chạy nhiều cửa sổ trên cùng 1 máy."""
        return f"{self.ip}:{self.tcp_port}"

    #Kiểm tra xem Peer này đã im lặng quá thời gian timeout chưa.
    def is_expired(self, timeout: float = PEER_TIMEOUT) -> bool:
        """Kiểm tra peer đã quá thời gian timeout (mặc định 10s) kể từ gói HELLO cuối chưa."""
        return (time.time() - self.last_seen) > timeout

    #Cập nhật lại thông tin trạng thái và làm mới thời gian nhìn thấy lần cuối.
    def touch(self, name: str, status: str) -> None:
        """Cập nhật tên, trạng thái và làm mới mốc thời gian `last_seen` khi nhận được gói HELLO mới."""
        self.name = name
        self.status = status
        self.last_seen = time.time()


class ChatMessage:
    def __init__(
        self,
        sender_name: str,
        text: str,
        is_me: bool = False,
        timestamp: Optional[str] = None,
        msg_type: str = "text",
        file_path: Optional[str] = None,
        file_size: int = 0
    ) -> None:
        """Khởi tạo bản ghi tin nhắn/file kèm người gửi, nội dung, cờ gửi/nhận, giờ HH:MM:SS và metadata tệp."""
        self.sender_name = sender_name
        self.text = text
        self.is_me = is_me
        self.timestamp = timestamp if timestamp is not None else time.strftime("%H:%M:%S")
        self.msg_type = msg_type
        self.file_path = file_path
        self.file_size = int(file_size)

    def format_line(self) -> str:
        """Trả về chuỗi hiển thị tin nhắn dạng `[Tên] nội dung` để in ra CLI hoặc log."""
        return f"[{self.sender_name}] {self.text}"

