"""
Module: core_common/models.py
Mục đích: Định nghĩa các cấu trúc dữ liệu thực thể chính (Entities).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin người dùng từ gói tin UDP / TCP Handshake:
        * Peer: (name: str, ip: str, tcp_port: int, status: str)
    + Dữ liệu chat từ UI hoặc Socket:
        * ChatMessage: (sender_name: str, text: str, is_me: bool)
- Đầu ra (Output):
    + Trả về đối tượng `Peer` với các phương thức/thuộc tính:
        * `peer_id` (str: "ip:port")
        * `is_expired(timeout: float) -> bool`
        * `touch(name: str, status: str) -> None`
    + Trả về đối tượng `ChatMessage` với phương thức:
        * `format_line() -> str` (VD: "[Quan] Hello world")
"""

import time
from typing import Optional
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
        status: str = ""
        last_seen: Optional[float] = None
    ) -> None:
        self.name = name
        self.ip = ip
        self.tcp_port = tcp_port
        self.status = status
    #Thời điểm nhìn thấy gói tin lần cuối
        self.last_seen: float = last_seen if last_seen is not None else time.time()
    

    #Định danh duy nhất của Peer trên toàn mạng LAN, định danh bằng cụm IP-Port
    def peer_id(self) -> str:
        return f"{self.id}:{self.tcp_port}"

    #Kiểm tra xem Peer này đã rời đi chưa, so sánh thời gian timeout với thời gian thực trừ lastseen
    def is_expired(self, timeout: float = PEER_TIMEOUT) -> bool:
        return (time.time() - self.last_seen) > timeout


    #Cập nhật lại thông tin trạng thái cho Peer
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

    ) -> None:
        self.sender_name = sender_name
        self.text = text
        self.is_me = is_me


    #Định dạng dòng hiển thị tin nhắn để render lên GUI/CLI       
    def format_line() -> str:
        return f"[{self.sender_name}] {self.text}"

