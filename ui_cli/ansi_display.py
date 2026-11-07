"""
Module: ui_cli/ansi_display.py
Mục đích: Quản lý hiển thị ký tự và vẽ lại dòng lệnh (Redraw) bằng mã điều khiển ANSI.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Chuỗi thông báo / tin nhắn mới cần in: (text: str)
    + Chuỗi ký tự người dùng đang gõ dở: (current_buffer: str)
    + Khóa bảo vệ in ấn: (print_lock: threading.Lock)
- Đầu ra (Output):
    + Sử dụng mã ANSI `\r\033[K` để:
        1. Xóa sạch dòng hiện tại mà người dùng đang gõ dở.
        2. In dòng tin nhắn mới đến ra màn hình.
        3. Khôi phục lại dấu nhắc `> ` cùng chuỗi đang gõ dở nguyên vẹn.
"""

