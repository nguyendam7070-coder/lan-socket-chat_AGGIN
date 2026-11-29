"""
Module: tcp_transport/tcp_server.py
Mục đích: Mở server socket lắng nghe kết nối TCP từ các bạn bè trong mạng LAN.

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `start_tcp_server(my_tcp_port: int, on_incoming_connection: Callable[[socket.socket, str, int], None], bind_ip: str = "0.0.0.0") -> Optional[socket.socket]`
  - Khởi tạo socket TCP, gán cổng my_tcp_port, bật SO_REUSEADDR, listen(5) và kích hoạt luồng _tcp_acceptor_loop.
• `_tcp_acceptor_loop(server_sock: socket.socket, on_incoming_connection: Callable) -> None`
  - Luồng TCP Acceptor Thread liên tục gọi sock.accept(), bóc tách (client_ip, client_port) và gọi on_incoming_connection.
• `stop_tcp_server(server_sock: Optional[socket.socket]) -> None`
  - Đóng server socket an toàn khi ứng dụng thoát hoặc tắt máy.
"""

import socket
import threading
import logging
from typing import Optional, Callable

logger = logging.getLogger("TCPServer")



def _tcp_acceptor_loop(
        server_sock: socket.socket,
        on_incoming_connection: Callable,
) -> None:
    """Vòng lặp nền gọi server_sock.accept() liên tục; mỗi kết nối mới đều chuyển cho callback on_incoming_connection(sock, ip, port)."""
    while True:
        try:
            client_sock, (client_ip, client_port) = server_sock.accept()
            logger.info(f"[TCP Server] Nhận kết nối mới từ {client_ip}:{client_port}")

            on_incoming_connection(client_sock, client_ip, client_port)
        except OSError:     
            break
        except Exception as e:
            logger.error(f"[TCP Server] Lỗi trong luồng Acceptor: {e}")


    #Khởi tạo socket lắng nghe trên cổng my_tcp_port và kích hoạt luồng TCP Acceptor 
def  start_tcp_server(
        my_tcp_port: int,
        on_incoming_connection: Callable[[socket.socket, str, int], None],
        bind_ip: str = "0.0.0.0"
) -> Optional[socket.socket]:
    try:
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((bind_ip, my_tcp_port))
        server_sock.listen(5)
        
        logger.info(f"[TCP Server] đang lắng nghe trên cổng {my_tcp_port}")

        acceptor_thread = threading.Thread(            
            target = _tcp_acceptor_loop,
            args = (server_sock, on_incoming_connection),
            name = "TCPAcceptorThread",
            daemon = True
        )
        acceptor_thread.start()
        return server_sock

    except OSError as e:
        logger.error(f"[TCP Server] Không thể mở cổng {my_tcp_port} -> {e}")
        return None


def stop_tcp_server(
    server_sock: Optional[socket.socket] 
    ) ->None:
    """Đóng server socket an toàn để giải phóng cổng TCP và kết thúc luồng _tcp_acceptor_loop."""
    if server_sock:
        try:
            server_sock.close()
            logger.info(f"[TCP Server] Đã đóng server socket thành công.")
        except Exception as e:
            logger.error(f"[TCP Server] Lõi đóng socket: {e}")
        