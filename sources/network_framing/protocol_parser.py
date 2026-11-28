# network_framing/protocol_parser.py
import socket
from typing import Any, Optional, Tuple

from network_framing.socket_reader import recv_until_pipe


def parse_next_frame(sock: socket.socket) -> Optional[Tuple[str, Any]]:
    """Đọc phần header của gói tin tiếp theo trên socket."""
    frame_type = recv_until_pipe(sock)
    if frame_type is None:
        return None

    if frame_type == "PEER":
        name = recv_until_pipe(sock)
        port_str = recv_until_pipe(sock)
        if name is None or port_str is None:
            return None
        try:
            return ("PEER", (name, int(port_str)))
        except ValueError:
            return None

    if frame_type == "MSG":
        length_str = recv_until_pipe(sock)
        if length_str is None:
            return None
        try:
            return ("MSG", int(length_str))
        except ValueError:
            return None

    if frame_type == "FILE":
        filename = recv_until_pipe(sock)
        size_str = recv_until_pipe(sock)
        if filename is None or size_str is None:
            return None
        try:
            return ("FILE", (filename, int(size_str)))
        except ValueError:
            return None

    if frame_type == "BYE":
        return ("BYE", None)

    return None
