"""
Module: chat_management/unread_tracker.py
Mục đích: Đếm và quản lý số tin nhắn chưa đọc khi có người thứ ba nhắn tới.

Thư viện cần dùng (Imports):
- `threading`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `UnreadTracker`:
• `increment_unread(peer_id: str) -> int`
  - Tăng số tin chưa đọc của peer_id lên 1 khi người đó gửi tin mà chưa mở khung chat.
• `get_unread_count(peer_id: str) -> int`
  - Lấy số tin nhắn chưa đọc của một peer cụ thể (mặc định 0).
• `reset_unread(peer_id: str) -> None`
  - Đặt lại số tin nhắn chưa đọc về 0 khi người dùng bấm vào xem chat.
• `has_unread() -> bool`
  - Kiểm tra xem có bất kỳ ai có tin nhắn chưa đọc hay không.
• `get_all_unread() -> Dict[str, int]`
  - Lấy bản sao từ điển toàn bộ các người có tin chưa đọc để hiển thị chuông 🔔(N).
"""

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
        """
        Tăng số tin chưa đọc của một bạn chat lên 1.
        :param peer_id: Chuỗi định danh bạn chat (VD: '192.168.1.11:5002').
        :return: Số lượng tin chưa đọc sau khi tăng.
        """
        with self._lock:
            current = self._unread_counts.get(peer_id, 0) + 1
            self._unread_counts[peer_id] = current
            return current

    def reset_unread(self, peer_id: str) -> int:
        """
        Đặt lại số tin chưa đọc của một bạn chat về 0 (ví dụ khi người dùng chuyển
        qua phòng chat của bạn đó).
        :return: Số lượng tin chưa đọc trước khi reset.
        """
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


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module chat_management/unread_tracker.py")
#     print("=" * 60)
# 
#     tracker = UnreadTracker()
# 
#     peer_huy = "192.168.1.12:5003"
#     peer_lan = "192.168.1.11:5002"
# 
#     print("--- 1. Huy nhan 3 tin, Lan nhan 1 tin ---")
#     tracker.increment_unread(peer_huy)
#     tracker.increment_unread(peer_huy)
#     tracker.increment_unread(peer_huy)
#     tracker.increment_unread(peer_lan)
# 
#     print(f"Huy co unread: {tracker.get_unread_count(peer_huy)} (Ky vong: 3)")
#     print(f"Lan co unread: {tracker.get_unread_count(peer_lan)} (Ky vong: 1)")
#     print(f"Tong unread he thong: {tracker.get_total_unread()} (Ky vong: 4)")
#     print(f"Co tin chua doc khong? {tracker.has_unread()} (Ky vong: True)")
# 
#     assert tracker.get_unread_count(peer_huy) == 3
#     assert tracker.get_unread_count(peer_lan) == 1
#     assert tracker.get_total_unread() == 4
# 
#     print("\n--- 2. Chuyen sang doc tin nhan cua Huy (reset) ---")
#     old_count = tracker.reset_unread(peer_huy)
#     print(f"Da reset cho Huy. So tin chua doc truoc do: {old_count}")
#     print(f"Huy co unread sau reset: {tracker.get_unread_count(peer_huy)} (Ky vong: 0)")
#     print(f"Tong unread he thong con lai: {tracker.get_total_unread()} (Ky vong: 1 - tin cua Lan)")
# 
#     assert tracker.get_unread_count(peer_huy) == 0
#     assert tracker.get_total_unread() == 1
# 
#     print("\n[THANH CONG] UnreadTracker hoat dong dung theo yeu cau.")
