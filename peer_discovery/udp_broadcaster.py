"""
Module: peer_discovery/udp_broadcaster.py
Mục đích: Phát bản tin hiện diện định kỳ (3s) ra mạng LAN cổng UDP 9999.

Thư viện cần dùng (Imports):
- `socket`, `time`, `threading`, `logging`, `typing`, `core_common.constants`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `create_broadcast_socket() -> socket.socket`
  - Tạo socket UDP cấu hình SOCK_DGRAM và bật SO_BROADCAST.
• `broadcast_once(sock, my_name: str, my_tcp_port: int, status: str, udp_port: int = 9999, broadcast_ip: str = "<broadcast>") -> None`
  - Đóng gói và phát đi 1 bản tin HELLO|<name>|<tcp_port>|<status> ra mạng LAN.
• `start_udp_broadcaster(my_name, my_tcp_port, get_status_callback, udp_port=9999, interval=3.0) -> Tuple[threading.Thread, threading.Event]`
  - Khởi tạo luồng ngầm phát định kỳ 3.0s một lần.
• `stop_udp_broadcaster(stop_event: threading.Event) -> None`
  - Đặt cờ dừng luồng broadcaster an toàn.
"""
import socket
import threading
import time
from typing import Callable

UDP_PORT = 9999
BROADCAST_INTERVAL = 3.0

class UDPBroadcaster:
    def __init__(
        self,
        my_name: str,
        my_tcp_port: int,
        get_status: Callable[[], str] = lambda: "online",
        broadcast_addr: str = "127.255.255.255"
    ):
        self.my_name = my_name
        self.my_tcp_port = my_tcp_port
        self.get_status = get_status
        self.broadcast_addr = broadcast_addr
        self._running = False
        self._thread: threading.Thread | None = None   

    def build_hello_packet(self) -> bytes:
        """" Gói tin chuẩn: HELLO|<name>|<tcp_port>|<status>""" 
        status = self.get_status()
        return f"HELLO|{self.my_name}|{self.my_tcp_port}|{status}".encode("utf-8")

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target = self._broadcast_loop, daemon = True)  
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def _broadcast_loop(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            while self._running:
                packet = self.build_hello_packet()
                sock.sendto(packet, (self.broadcast_addr, UDP_PORT))
                time.sleep(BROADCAST_INTERVAL)
        finally:
            sock.close()
