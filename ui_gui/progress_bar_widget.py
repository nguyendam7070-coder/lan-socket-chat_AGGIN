"""
Module: ui_gui/progress_bar_widget.py
Mục đích: Widget thanh tiến trình phần trăm truyền/nhận file (CTkProgressBar).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tín hiệu tiến độ từ Tầng File:
        * (direction: str, filename: str, total_size: int, pct: int, done: bool)
- Đầu ra (Output):
    + Cập nhật độ dài thanh tiến trình: giá trị từ `0.0` đến `1.0`.
    + Nhãn hiển thị tiến độ: `[TX/RX] <filename> (2.4 MB) - 45%`.
    + Ẩn thanh tiến trình khi hoàn tất hoặc lỗi.
"""

