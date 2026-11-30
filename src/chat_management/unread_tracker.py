# chat_management/unread_tracker.py
import sys
import os
import threading
from typing import Dict

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class UnreadTracker:
    """
    Quản lý số lượng tin nhắn chưa đọc (unread counter) cho từng bạn bè.
    Được đồng bộ bằng threading.RLock để đảm bảo tính toàn vẹn khi nhiều tin nhắn
    từ nhiều đối tác cùng đổ về.
    """

    def __init__(self) -> None:
        """Khởi tạo từ điển đếm số tin nhắn chưa đọc theo peer_id cùng RLock bảo vệ đa luồng."""
        self._lock = threading.RLock()
        # Cấu trúc: {peer_id: unread_count}
        self._unread_counts: Dict[str, int] = {}

    def increment_unread(self, peer_id: str) -> int:
        """Tăng số tin chưa đọc của một bạn chat lên 1."""
        with self._lock:
            current = self._unread_counts.get(peer_id, 0) + 1
            self._unread_counts[peer_id] = current
            return current

    def reset_unread(self, peer_id: str) -> int:
        """Đặt lại số tin chưa đọc của một bạn chat về 0 (ví dụ khi người dùng chuyển"""
        with self._lock:
            previous = self._unread_counts.get(peer_id, 0)
            self._unread_counts[peer_id] = 0
            return previous

    def get_unread_count(self, peer_id: str) -> int:
        """Lấy số tin chưa đọc hiện tại của một bạn chat."""
        with self._lock:
            return self._unread_counts.get(peer_id, 0)

    def get_total_unread(self) -> int:
        """Tính tổng số tin nhắn chưa đọc từ tất cả mọi người."""
        with self._lock:
            return sum(self._unread_counts.values())

    def get_all_unread(self) -> Dict[str, int]:
        """Lấy bản sao từ điển thống kê unread của tất cả bạn bè."""
        with self._lock:
            return dict(self._unread_counts)

    def has_unread(self) -> bool:
        """Kiểm tra xem có bất kỳ tin nhắn nào chưa đọc hay không."""
        return self.get_total_unread() > 0

