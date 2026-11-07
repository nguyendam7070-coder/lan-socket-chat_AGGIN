"""
Module: file_transfer/file_sender.py
Mục đích: Luồng riêng gửi file nhị phân theo từng khối 64KB kèm tính phần trăm tiến độ.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Đường dẫn file cần gửi: (filepath: str)
    + Thông tin người nhận: (target_ip: str, target_port: int)
    + Callbacks báo tiến độ: (progress_callback: Callable)
- Đầu ra (Output):
    + Mở kết nối TCP phụ gửi Header `FILE|<name>|<size>|` và dữ liệu nhị phân.
    + Cập nhật tiến độ liên tục:
        * `progress_callback(direction="tx", filename=..., total_bytes=..., pct=int, done=bool)`
    + Không làm gián đoạn luồng chat chính.
"""

