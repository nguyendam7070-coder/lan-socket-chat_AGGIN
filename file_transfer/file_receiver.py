"""
Module: file_transfer/file_receiver.py
Mục đích: Nhận luồng byte file từ socket, lưu vào file tạm .part và đổi tên khi hoàn tất.

Thư viện cần dùng (Imports):
- `os`, `socket`, `logging`, `typing`, `core_common.constants`, `network_framing.socket_reader`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `receive_file_stream(sock: socket.socket, filename: str, total_size: int, save_dir: str = "downloads", progress_callback: Optional[Callable] = None) -> Optional[str]`
  - Nhận luồng byte từ socket theo từng khối 64KB, ghi vào downloads/<filename>.part và đổi tên thành downloads/<filename> khi xong 100%.
  - Báo tiến độ nhận: progress_callback(direction="rx", filename, total_bytes, pct, done).
• `cleanup_partial_file(partial_filepath: str) -> None`
  - Tự động xóa file .part dở dang khi bị đứt mạng hoặc gặp lỗi ghi đĩa.
"""

import sys
import os
import socket
from typing import Optional, Callable

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.constants import CHUNK_SIZE, DOWNLOAD_DIR


class FileReceiver:
    """
    Xử lý nhận luồng byte dữ liệu file qua TCP Socket.
    Đảm bảo kiểm tra lỗi, tính phần trăm tiến độ và tự dọn dẹp file .part khi đứt kết nối.
    """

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
        """
        Nhận toàn bộ dữ liệu file từ socket.
        :param sock: Socket TCP đang kết nối với người gửi.
        :param filename: Tên file do người gửi cung cấp.
        :param total_size: Tổng dung lượng (bytes).
        :param progress_callback: Hàm báo tiến độ nhận về UI.
        :return: Đường dẫn tuyệt đối tới file đã lưu thành công.
        """
        # Làm sạch tên file để chống tấn công Directory Traversal (VD: "../../etc/passwd")
        safe_filename = os.path.basename(filename).replace("/", "_").replace("\\", "_")
        if not safe_filename:
            safe_filename = "unnamed_received_file"

        # Đường dẫn file tạm .part và file chính thức
        part_filepath = os.path.join(self.download_dir, f"{safe_filename}.part")
        final_filepath = os.path.join(self.download_dir, safe_filename)

        # Nếu file đã tồn tại trùng tên, đổi tên để không ghi đè (VD: file(1).png)
        base, ext = os.path.splitext(safe_filename)
        counter = 1
        while os.path.exists(final_filepath):
            final_filepath = os.path.join(self.download_dir, f"{base}_{counter}{ext}")
            counter += 1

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

            # Đổi tên từ .part sang file chính thức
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


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module file_transfer/file_receiver.py")
#     print("=" * 60)
# 
#     test_download_dir = "test_downloads"
#     receiver = FileReceiver(download_dir=test_download_dir)
# 
#     # 1. Test trường hợp nhận file thành công 100%
#     print("\n--- Test 1: Nhan file thanh cong ---")
#     server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#     server_sock.bind(("127.0.0.1", 0))
#     server_sock.listen(1)
#     port = server_sock.getsockname()[1]
# 
#     dummy_content = b"Xin chao, day la file du lieu thu nghiem!" * 1000
#     dummy_size = len(dummy_content)
# 
#     def sender_client():
#         s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#         s.connect(("127.0.0.1", port))
#         s.sendall(dummy_content)
#         s.close()
# 
#     import threading
#     threading.Thread(target=sender_client, daemon=True).start()
# 
#     conn, _ = server_sock.accept()
#     saved_path = receiver.receive_file(
#         sock=conn,
#         filename="tailieu.txt",
#         total_size=dummy_size,
#         progress_callback=lambda direction, filename, total_bytes, current_bytes, pct, done: print(f"   [{direction.upper()}] {filename}: {pct}%"),
#     )
#     conn.close()
#     server_sock.close()
# 
#     print(f"File da nhan luu tai: {saved_path}")
#     assert os.path.exists(saved_path), "File khong ton tai!"
#     assert os.path.getsize(saved_path) == dummy_size, "Kich thuoc file khong khop!"
#     print("[THANH CONG] Nhan file hoan chinh thanh cong.")
# 
#     # 2. Test trường hợp ngắt mạng đột ngột (phải xóa file .part)
#     print("\n--- Test 2: Dut mang giua chung (Kiem tra co che tu don dep file .part) ---")
#     server_sock2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#     server_sock2.bind(("127.0.0.1", 0))
#     server_sock2.listen(1)
#     port2 = server_sock2.getsockname()[1]
# 
#     def faulty_sender():
#         s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#         s.connect(("127.0.0.1", port2))
#         s.sendall(b"12345")  # Gửi chỉ 5 bytes rồi đóng kết nối đột ngột
#         s.close()
# 
#     threading.Thread(target=faulty_sender, daemon=True).start()
#     conn2, _ = server_sock2.accept()
# 
#     try:
#         receiver.receive_file(
#             sock=conn2,
#             filename="file_loi.zip",
#             total_size=1000000,  # Báo 1MB nhưng sender chỉ gửi 5 bytes rồi đứt
#         )
#     except ConnectionResetError as e:
#         print(f"Bat duoc ngoai le du kien: {e}")
# 
#     conn2.close()
#     server_sock2.close()
# 
#     part_file = os.path.join(test_download_dir, "file_loi.zip.part")
#     print(f"Kiem tra file .part con ton tai khong: {os.path.exists(part_file)}")
#     assert not os.path.exists(part_file), "Loi: File .part van chua bi xoa khi dut mang!"
#     print("[THANH CONG] Co che tu xoa file .part khi dut ket noi hoat dong dung theo yeu cau.")
# 
#     # Dọn dẹp thư mục test
#     import shutil
#     shutil.rmtree(test_download_dir)
