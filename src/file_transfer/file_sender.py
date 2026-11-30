# file_transfer/file_sender.py
import sys
import os
import socket
import threading
from typing import Optional, Callable

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.constants import CHUNK_SIZE


class FileSenderThread(threading.Thread):
    """
    Luồng riêng biệt để gửi file qua kết nối TCP phụ.
    Tách biệt hoàn toàn với luồng chat để việc gửi file dung lượng lớn (10MB - 100MB)
    không làm nghẽn hoặc đơ cửa sổ trò chuyện.
    """

    def __init__(
        self,
        filepath: str,
        target_ip: str,
        target_port: int,
        progress_callback: Optional[Callable] = None,
        on_success: Optional[Callable[[str, int], None]] = None,
        on_error: Optional[Callable[[str, str], None]] = None,
        sender_name: Optional[str] = None,
        sender_tcp_port: Optional[int] = None,
    ) -> None:
        """Khởi tạo luồng daemon gửi file với thông tin tệp, địa chỉ đích, các callback và thông tin handshake tùy chọn."""
        super().__init__(daemon=True, name=f"FileSender-{os.path.basename(filepath)}")
        self.filepath = filepath
        self.target_ip = target_ip
        self.target_port = target_port
        self.progress_callback = progress_callback
        self.on_success = on_success
        self.on_error = on_error
        self.sender_name = sender_name
        self.sender_tcp_port = sender_tcp_port

    def run(self) -> None:
        """Mở kết nối TCP phụ tới người nhận, gửi gói PEER (nếu có) + header FILE, truyền từng khối 64KB kèm cập nhật tiến độ."""
        filename = os.path.basename(self.filepath)

        # 1. Kiểm tra file tồn tại
        if not os.path.isfile(self.filepath):
            err_msg = f"Tệp tin không tồn tại: {self.filepath}"
            if self.on_error:
                self.on_error(filename, err_msg)
            return

        total_size = os.path.getsize(self.filepath)

        sock = None
        try:
            # 2. Mở kết nối TCP phụ tới người nhận
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5.0)  # Timeout kết nối 5 giây
            sock.connect((self.target_ip, self.target_port))

            # 3. Đóng gói Handshake (nếu có) và Header: FILE|<filename>|<total_size>|
            # Chú ý: filename mã hóa utf-8
            handshake = b""
            if self.sender_name and self.sender_tcp_port:
                handshake = f"PEER|{self.sender_name}|{self.sender_tcp_port}|".encode("utf-8")
            header = f"FILE|{filename}|{total_size}|".encode("utf-8")
            sock.sendall(handshake + header)

            # 4. Gửi nội dung nhị phân theo từng khối CHUNK_SIZE (64KB)
            sent_bytes = 0
            sock.settimeout(15.0)  # Timeout trong quá trình truyền dữ liệu

            if total_size == 0 and self.progress_callback:
                try:
                    self.progress_callback(
                        direction="tx",
                        filename=filename,
                        total_bytes=0,
                        current_bytes=0,
                        pct=100,
                        done=True,
                    )
                except Exception as e:
                    print(f"[FileSender] Lỗi callback tiến độ: {e}")

            with open(self.filepath, "rb") as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    sock.sendall(chunk)
                    sent_bytes += len(chunk)

                    pct = int(sent_bytes * 100 / total_size) if total_size > 0 else 100
                    if self.progress_callback:
                        try:
                            self.progress_callback(
                                direction="tx",
                                filename=filename,
                                total_bytes=total_size,
                                current_bytes=sent_bytes,
                                pct=pct,
                                done=(sent_bytes >= total_size),
                            )
                        except Exception as e:
                            print(f"[FileSender] Lỗi callback tiến độ: {e}")

            if self.on_success:
                self.on_success(filename, total_size)

        except Exception as e:
            err_msg = f"Lỗi gửi file: {e}"
            if self.on_error:
                self.on_error(filename, err_msg)
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass


def send_file_async(
    filepath: str,
    target_ip: str,
    target_port: int,
    progress_callback: Optional[Callable] = None,
    on_success: Optional[Callable[[str, int], None]] = None,
    on_error: Optional[Callable[[str, str], None]] = None,
    sender_name: Optional[str] = None,
    sender_tcp_port: Optional[int] = None,
) -> FileSenderThread:
    """Hàm tiện ích khởi chạy luồng gửi file ngầm không chặn luồng chính."""
    sender = FileSenderThread(
        filepath=filepath,
        target_ip=target_ip,
        target_port=target_port,
        progress_callback=progress_callback,
        on_success=on_success,
        on_error=on_error,
        sender_name=sender_name,
        sender_tcp_port=sender_tcp_port,
    )
    sender.start()
    return sender
