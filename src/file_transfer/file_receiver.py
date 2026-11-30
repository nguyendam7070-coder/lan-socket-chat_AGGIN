# file_transfer/file_receiver.py
import sys
import os
import socket
import threading
import uuid
from typing import Optional, Callable

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.constants import CHUNK_SIZE, DOWNLOAD_DIR


class FileReceiver:
    """
    Xử lý nhận luồng byte dữ liệu file qua TCP Socket.
    Đảm bảo kiểm tra lỗi, tính phần trăm tiến độ và tự dọn dẹp file .part khi đứt kết nối.
    """

    _rename_lock = threading.Lock()

    def __init__(self, download_dir: str = DOWNLOAD_DIR) -> None:
        """Khởi tạo bộ nhận file với thư mục lưu trữ đích và tự động tạo thư mục nếu chưa tồn tại."""
        self.download_dir = download_dir
        os.makedirs(self.download_dir, exist_ok=True)

    def receive_file(
        self,
        sock: socket.socket,
        filename: str,
        total_size: int,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        """Nhận toàn bộ dữ liệu file từ socket."""
        # Làm sạch tên file để chống tấn công Directory Traversal (VD: "../../etc/passwd")
        safe_filename = os.path.basename(filename).replace("/", "_").replace("\\", "_")
        if not safe_filename:
            safe_filename = "unnamed_received_file"

        # Đường dẫn file tạm .part duy nhất theo từng lượt truyền (tránh xung đột khi nhiều người gửi cùng tên file)
        part_filepath = os.path.join(self.download_dir, f"{safe_filename}.{uuid.uuid4().hex[:8]}.part")
        final_filepath = os.path.join(self.download_dir, safe_filename)

        received_bytes = 0
        file_obj = None

        try:
            file_obj = open(part_filepath, "wb")

            if total_size == 0 and progress_callback:
                try:
                    progress_callback(
                        direction="rx",
                        filename=safe_filename,
                        total_bytes=0,
                        current_bytes=0,
                        pct=100,
                        done=True,
                    )
                except Exception as e:
                    print(f"[FileReceiver] Lỗi callback tiến độ: {e}")

            # Đọc theo từng khối CHUNK_SIZE (64KB)
            while received_bytes < total_size:
                bytes_to_read = min(CHUNK_SIZE, total_size - received_bytes)
                chunk = sock.recv(bytes_to_read)
                if not chunk:
                    raise ConnectionResetError(
                        f"Mất kết nối đột ngột giữa chừng khi mới nhận {received_bytes}/{total_size} bytes!"
                    )

                file_obj.write(chunk)
                received_bytes += len(chunk)

                pct = int(received_bytes * 100 / total_size) if total_size > 0 else 100
                if progress_callback:
                    try:
                        progress_callback(
                            direction="rx",
                            filename=safe_filename,
                            total_bytes=total_size,
                            current_bytes=received_bytes,
                            pct=pct,
                            done=(received_bytes >= total_size),
                        )
                    except Exception as e:
                        print(f"[FileReceiver] Lỗi callback tiến độ: {e}")

            # Đóng file trước khi đổi tên
            file_obj.close()
            file_obj = None

            # Khóa đồng bộ chọn tên đích và đổi tên từ .part sang file chính thức
            with self._rename_lock:
                base, ext = os.path.splitext(safe_filename)
                counter = 1
                while os.path.exists(final_filepath):
                    final_filepath = os.path.join(self.download_dir, f"{base}_{counter}{ext}")
                    counter += 1
                os.replace(part_filepath, final_filepath)
            return final_filepath

        except Exception as e:
            # Nếu có lỗi hoặc rớt mạng: Đóng file và XÓA NGAY file .part dở dang (Yêu cầu Mục 5.3)
            if file_obj:
                try:
                    file_obj.close()
                except Exception:
                    pass

            if os.path.exists(part_filepath):
                try:
                    os.remove(part_filepath)
                    print(f"[DON DEP] Da xoa file do dang: {part_filepath}")
                except Exception as del_err:
                    print(f"[FileReceiver] Không thể xóa file tạm {part_filepath}: {del_err}")

            raise e
