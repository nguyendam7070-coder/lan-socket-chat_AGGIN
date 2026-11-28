# tcp_transport/tcp_server.py
import socket
import threading
import logging
from typing import Optional, Callable

logger = logging.getLogger("TCPServer")


def _tcp_acceptor_loop(
        server_sock: socket.socket,
        on_incoming_connection: Callable,
) -> None:
    while True:
        try:
            client_sock, (client_ip, client_port) = server_sock.accept()
            logger.info(f"[TCP Server] Nhận kết nối mới từ {client_ip}:{client_port}")

            on_incoming_connection(client_sock, client_ip, client_port)
        except OSError:     
            break
        except Exception as e:
            logger.error(f"[TCP Server] Lỗi trong luồng Acceptor: {e}")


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
    if server_sock:
        try:
            server_sock.close()
            logger.info(f"[TCP Server] Đã đóng server socket thành công.")
        except Exception as e:
            logger.error(f"[TCP Server] Lõi đóng socket: {e}")

