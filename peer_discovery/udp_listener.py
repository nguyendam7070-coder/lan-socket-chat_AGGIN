"""
Module: peer_discovery/udp_listener.py
Mục đích: Lắng nghe cổng UDP 9999 để phát hiện bạn bè trong mạng LAN.

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`, `core_common.constants`, `core_common.utils`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `create_listener_socket(udp_port: int = 9999) -> socket.socket`
  - Tạo socket UDP bind cổng 9999 trên "0.0.0.0", bật SO_REUSEADDR và SO_BROADCAST.
• `parse_udp_packet(data_bytes, sender_addr, local_ips, my_tcp_port) -> Optional[Tuple[str, str, int, str]]`
  - Phân tích gói tin UDP, kiểm tra định dạng HELLO và lọc bỏ các gói tin do chính máy mình phát ra.
• `start_udp_listener(on_peer_hello: Callable[[str, str, int, str], None], my_tcp_port: int, udp_port=9999) -> Tuple[socket.socket, threading.Thread, threading.Event]`
  - Khởi chạy luồng nền lắng nghe gói tin UDP và kích hoạt callback on_peer_hello.
• `stop_udp_listener(sock: socket.socket, stop_event: threading.Event) -> None`
  - Dừng luồng lắng nghe và giải phóng socket cổng 9999.
"""
import socket
import threading
from typing import Callable, Iterable, Optional

UDP_PORT = 9999


class UDPListener:
    def __init__ (
      self,
      my_tcp_port: int,
      local_ips: Iterable[str],
      on_peer_hello: Callable[[str, str, int, str], None]  
    ):
        self.my_tcp_port = my_tcp_port
        self.local_ips = set(local_ips) | {"127.0.0.1"}
        self.on_peer_hello = on_peer_hello
        self._running = False
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target = self._listen_loop, daemon = True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass

    def _is_self_packet(self, sender_ip: str, tcp_port: int) -> bool:
        return sender_ip in self.local_ips and tcp_port == self.my_tcp_port

    def _listen_loop(self) -> None:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            except OSError:
                pass
            sock.bind(("", UDP_PORT))
            self._sock = sock
    
            try:
                while self._running:
                    try:
                        data, addr = sock.recvfrom(1024)
                    except OSError:
                        break
    
                    sender_ip = addr[0]
                    text = data.decode("utf-8", errors="ignore").strip()
                    parts = text.split("|")
                    if len(parts) != 4 or parts[0] != "HELLO":
                        continue
    
                    _, name, port_str, status = parts
                    try:
                        tcp_port = int(port_str)
                    except ValueError:
                        continue
    
                    if self._is_self_packet(sender_ip, tcp_port):
                        continue
    
                    if sender_ip in self.local_ips:
                        sender_ip = "127.0.0.1"

                    self.on_peer_hello(name, sender_ip, tcp_port, status)
            finally:
                sock.close()