"""
Module: main.py
Mục đích: Điểm khởi chạy chính toàn hệ thống, tiếp nhận tham số CLI và kết nối các tầng kiến trúc.

Thư viện cần dùng (Imports):
- `sys`, `argparse`, `logging`, `signal`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `parse_arguments() -> argparse.Namespace`
  - Tiếp nhận tham số CLI: `--name <str>`, `--port <int>`, `--cli`, `--mock`.
• `setup_logging(level: int = logging.INFO) -> None`
  - Cấu hình format logging toàn hệ thống.
• `setup_shutdown_handlers(cleanup_callbacks: List[Callable[[], None]]) -> None`
  - Bắt tín hiệu ngắt (Ctrl+C / Đóng cửa sổ) để giải phóng tài nguyên an toàn.
• `main() -> None`
  - Khởi tạo các module hạ tầng (core_common, peer_discovery, network_framing, tcp_transport) và mở UI tương ứng.
"""
