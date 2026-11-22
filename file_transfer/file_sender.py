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
