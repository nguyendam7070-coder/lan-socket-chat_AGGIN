"""
Module: ui_gui/main_window.py
Mục đích: Lớp cửa sổ chính (CustomTkinter Dark Mode) tích hợp Sidebar và Chat Area.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Dữ liệu cấu hình: (my_name: str, my_tcp_port: int)
    + Bộ điều phối logic: (controller: ChatController / SessionManager)
- Đầu ra (Output):
    + Hiển thị giao diện đồ họa chính cho người dùng.
    + Nhận tương tác chuột/bàn phím và gửi yêu cầu xuống Tầng Lệnh / Logic.
    + Hàm thread-safe cập nhật giao diện từ luồng mạng: `self.after(0, ...)`.
"""

