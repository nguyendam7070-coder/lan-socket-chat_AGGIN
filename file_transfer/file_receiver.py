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
