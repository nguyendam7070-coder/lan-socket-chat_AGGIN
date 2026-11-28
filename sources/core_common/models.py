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
        self.name = name
        self.ip = ip
        self.tcp_port = int(tcp_port)
        self.status = status
        self.last_seen: float = last_seen if last_seen is not None else time.time()

    @property
    def peer_id(self) -> str:
        return f"{self.ip}:{self.tcp_port}"

    def is_expired(self, timeout: float = PEER_TIMEOUT) -> bool:
        return (time.time() - self.last_seen) > timeout

    def touch(self, name: str, status: str) -> None:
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
        self.sender_name = sender_name
        self.text = text
        self.is_me = is_me
        self.timestamp = timestamp if timestamp is not None else time.strftime("%H:%M:%S")
        self.msg_type = msg_type
        self.file_path = file_path
        self.file_size = int(file_size)

    def format_line(self) -> str:
        return f"[{self.sender_name}] {self.text}"

