"""
Module: mock_testing/mock_controller.py
Mục đích: Giả lập bộ điều khiển logic với 3 người bạn ảo (Minh, Lan, Huy) để test UI mà không cần mạng LAN.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Callback cập nhật UI: (ui_callbacks: dict)
    + Yêu cầu gửi tin nhắn hoặc chọn bạn từ UI.
- Đầu ra (Output):
    + Cung cấp danh sách bạn ảo có trạng thái `online`, `away`.
    + Tự động tạo phản hồi tin nhắn giả sau 1–2 giây để người phát triển kiểm tra hiển thị.
    + Giả lập tiến trình gửi/nhận file `0% ... 100%`.
"""

