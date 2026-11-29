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
from typing import Callable, List

try:
    from core_common.utils import get_all_local_ips
except ImportError:
    def get_all_local_ips() -> List[str]:
        """Hàm dự phòng trả về ['127.0.0.1'] nếu không import được tiện ích lấy IP mạng nội bộ."""
        return ["127.0.0.1"]

UDP_PORT = 9999
BROADCAST_INTERVAL = 3.0


class UDPBroadcaster:
    def __init__(
        self,
        my_name: str,
        my_tcp_port: int,
        get_status: Callable[[], str] = lambda: "online",
        broadcast_addr: str = "255.255.255.255"
    ):
        """Khởi tạo bộ phát hiện diện UDP với tên, cổng TCP, callback lấy trạng thái và địa chỉ broadcast."""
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
        """Bật cờ hoạt động và khởi chạy luồng nền daemon phát gói HELLO định kỳ."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._broadcast_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Đặt cờ _running = False để dừng vòng lặp phát UDP broadcast một cách an toàn."""
        self._running = False

    def _send_broadcast_tick(self, main_sock: socket.socket, packet: bytes) -> None:
        """Phát 1 gói HELLO qua địa chỉ broadcast chính, loopback 127.255.255.255 và subnet broadcast của từng card mạng LAN."""
        try:
            main_sock.sendto(packet, (self.broadcast_addr, UDP_PORT))
        except OSError:
            pass

        if self.broadcast_addr in ("255.255.255.255", "<broadcast>"):
            try:
                main_sock.sendto(packet, ("127.255.255.255", UDP_PORT))
            except OSError:
                pass

            for ip in get_all_local_ips():
                if not ip or ip.startswith("127.") or ip.count(".") != 3:
                    continue
                if_sock = None
                try:
                    if_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    if_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    if_sock.bind((ip, 0))
                    parts = ip.split(".")
                    subnet_bcast = f"{parts[0]}.{parts[1]}.{parts[2]}.255"
                    for target in ("255.255.255.255", subnet_bcast):
                        try:
                            if_sock.sendto(packet, (target, UDP_PORT))
                        except OSError:
                            pass
                except OSError:
                    pass
                finally:
                    if if_sock is not None:
                        try:
                            if_sock.close()
                        except OSError:
                            pass

    def _broadcast_loop(self) -> None:
        """Mở socket UDP bật SO_BROADCAST, tạo gói HELLO và phát định kỳ mỗi 3 giây (chia nhịp ngủ 0.2s để thoát nhanh)."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            while self._running:
                packet = self.build_hello_packet()
                self._send_broadcast_tick(sock, packet)
                slept = 0.0
                while self._running and slept < BROADCAST_INTERVAL:
                    step = min(0.2, BROADCAST_INTERVAL - slept)
                    time.sleep(step)
                    slept += step
        finally:
            sock.close()
