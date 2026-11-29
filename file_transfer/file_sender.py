"""
Module: file_transfer/file_sender.py
Mục đích: Luồng riêng gửi file nhị phân theo từng khối 64KB kèm tính phần trăm tiến độ.

Thư viện cần dùng (Imports):
- `os`, `socket`, `threading`, `logging`, `typing`, `core_common.constants`, `network_framing.protocol_packer`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `FileSenderThread(threading.Thread)`:
• `__init__(filepath: str, target_ip: str, target_port: int, progress_callback: Callable)`
  - Khởi tạo luồng gửi file độc lập với đường dẫn file, thông tin người nhận và callback tiến độ.
• `run() -> None`
  - Mở socket TCP phụ, gửi Header FILE|<name>|<size>|, gửi từng khối 64KB và cập nhật tiến độ (0%..100%).
• `start_file_sender(filepath: str, target_ip: str, target_port: int, progress_callback: Callable) -> threading.Thread`
  - Hàm tiện ích khởi tạo và chạy luồng FileSenderThread không làm đơ giao diện.
"""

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
    """
    Hàm tiện ích khởi chạy luồng gửi file ngầm không chặn luồng chính.
    """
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


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module file_transfer/file_sender.py")
#     print("=" * 60)
# 
#     # Tạo một file giả lập 200KB để test
#     test_file = "test_dummy_file.dat"
#     with open(test_file, "wb") as f:
#         f.write(b"0" * 200 * 1024)
# 
#     # Giả lập 1 server socket nhận để test luồng gửi
#     server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#     server_sock.bind(("127.0.0.1", 0))
#     server_sock.listen(1)
#     port = server_sock.getsockname()[1]
# 
#     def dummy_server():
#         conn, _ = server_sock.accept()
#         total = 0
#         while True:
#             data = conn.recv(65536)
#             if not data:
#                 break
#             total += len(data)
#         conn.close()
#         server_sock.close()
# 
#     server_thread = threading.Thread(target=dummy_server, daemon=True)
#     server_thread.start()
# 
#     def on_progress(direction, filename, total_bytes, current_bytes, pct, done):
#         print(f"   [{direction.upper()}] {filename}: {pct}% ({current_bytes}/{total_bytes} bytes) - Xong: {done}")
# 
#     def on_done(filename, size):
#         print(f"\n[HOAN TAT] File '{filename}' ({size} bytes) da duoc gui thanh cong.")
# 
#     print(f"Bat dau gui file thu nghiem '{test_file}' toi cong {port}...")
#     sender = send_file_async(
#         filepath=test_file,
#         target_ip="127.0.0.1",
#         target_port=port,
#         progress_callback=on_progress,
#         on_success=on_done,
#     )
#     sender.join(timeout=5.0)
# 
#     # Dọn dẹp file test
#     if os.path.exists(test_file):
#         os.remove(test_file)
# 
#     print("\n[THANH CONG] FileSenderThread hoat dong dung theo yeu cau.")
