"""
Module: main.py
Mục đích: Điểm khởi chạy chính toàn hệ thống, tiếp nhận tham số CLI và kết nối các tầng kiến trúc.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tham số dòng lệnh người dùng nhập vào:
        * `--name <str>`: Tên hiển thị người dùng (mặc định "Quan").
        * `--port <int>`: Cổng TCP lắng nghe của máy (mặc định 5000).
        * `--cli`: Chạy chế độ Console thay vì GUI.
        * `--mock`: Chạy chế độ kiểm thử bạn ảo độc lập.
- Đầu ra (Output):
    + Khởi tạo các module hạ tầng tương ứng:
        * Khởi tạo `core_common/`, `peer_discovery/`, `network_framing/`, `tcp_transport/`.
        * Kết nối bộ điều khiển `chat_management/` với `ui_gui/` hoặc `ui_cli/`.
        * Lắng nghe tín hiệu ngắt (Ctrl+C / Đóng cửa sổ) để giải phóng tài nguyên an toàn.
"""

