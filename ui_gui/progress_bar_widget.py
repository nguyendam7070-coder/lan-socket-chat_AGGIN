"""
Module: ui_gui/progress_bar_widget.py
Mục đích: Widget thanh tiến trình phần trăm truyền/nhận file (CTkProgressBar).

Thư viện cần dùng (Imports):
- `customtkinter`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `ProgressBarWidget(customtkinter.CTkFrame)`:
• `__init__(master: Any, **kwargs)`
  - Khởi tạo thanh tiến trình và nhãn hiển thị tiến độ.
• `update_progress(direction: str, filename: str, total_size: int, pct: int, done: bool) -> None`
  - Cập nhật độ dài thanh tiến trình từ 0.0 đến 1.0, hiển thị nhãn: `[TX/RX] <filename> (2.4 MB) - 45%`.
• `reset_and_hide() -> None`
  - Ẩn thanh tiến trình khi hoàn tất hoặc lỗi.
"""
