"""
Module: chat_management/message_store.py
Mục đích: Lưu trữ lịch sử tin nhắn của từng người dùng, đồng bộ an toàn qua RLock.

Thư viện cần dùng (Imports):
- `threading`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `MessageStore`:
• `append_message(peer_id: str, message: ChatMessage) -> None`
  - Lưu tin nhắn mới vào danh sách lịch sử của peer_id (đồng bộ qua threading.RLock).
• `get_history(peer_id: str) -> List[ChatMessage]`
  - Lấy bản sao danh sách lịch sử trò chuyện của peer_id.
• `clear_history(peer_id: str) -> None`
  - Xóa sạch toàn bộ tin nhắn đã lưu của một peer.
• `get_all_stored_peers() -> List[str]`
  - Lấy danh sách toàn bộ peer_id từng có lịch sử nhắn tin.
"""

import sys
import os
import threading
from typing import Dict, List

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.models import ChatMessage


class MessageStore:
    """
    Quản lý bộ nhớ lưu trữ lịch sử tin nhắn trò chuyện giữa người dùng và các đối tác.
    Sử dụng threading.RLock để bảo đảm an toàn tuyệt đối trong môi trường đa luồng
    (khi các luồng TCP Receiver cùng lúc nhận tin nhắn từ nhiều bạn bè khác nhau).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # Cấu trúc: {peer_id: [ChatMessage, ChatMessage, ...]}
        self._histories: Dict[str, List[ChatMessage]] = {}

    def append_message(self, peer_id: str, message: ChatMessage) -> None:
        """
        Lưu một tin nhắn mới vào lịch sử hội thoại với một peer.
        :param peer_id: Khóa định danh của bạn chat (VD: '192.168.1.10:5001').
        :param message: Đối tượng ChatMessage.
        """
        with self._lock:
            if peer_id not in self._histories:
                self._histories[peer_id] = []
            self._histories[peer_id].append(message)

    def get_history(self, peer_id: str) -> List[ChatMessage]:
        """
        Lấy toàn bộ danh sách lịch sử tin nhắn đã trao đổi với peer.
        Trả về một danh sách bản sao (shallow copy) để bên ngoài đọc an toàn mà không làm nghẽn Lock.
        """
        with self._lock:
            return list(self._histories.get(peer_id, []))

    def clear_history(self, peer_id: str) -> None:
        """Xóa sạch lịch sử tin nhắn với một peer (ví dụ khi rời phòng hoặc dọn dẹp)."""
        with self._lock:
            if peer_id in self._histories:
                self._histories[peer_id].clear()

    def get_all_peer_ids(self) -> List[str]:
        """Lấy danh sách tất cả các peer_id đã từng phát sinh tin nhắn."""
        with self._lock:
            return list(self._histories.keys())


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module chat_management/message_store.py")
#     print("=" * 60)
# 
#     store = MessageStore()
# 
#     # Thử nghiệm ghi tin nhắn đa luồng
#     def worker_send_messages(peer_id: str, count: int, sender_name: str):
#         for i in range(count):
#             msg = ChatMessage(
#                 sender_name=sender_name,
#                 text=f"Tin nhắn thứ {i+1} từ {sender_name}",
#                 is_me=(sender_name == "Tôi"),
#             )
#             store.append_message(peer_id, msg)
# 
#     t1 = threading.Thread(target=worker_send_messages, args=("192.168.1.10:5001", 10, "Minh"))
#     t2 = threading.Thread(target=worker_send_messages, args=("192.168.1.10:5001", 10, "Tôi"))
#     t3 = threading.Thread(target=worker_send_messages, args=("192.168.1.11:5002", 5, "Lan"))
# 
#     t1.start(); t2.start(); t3.start()
#     t1.join(); t2.join(); t3.join()
# 
#     minh_history = store.get_history("192.168.1.10:5001")
#     lan_history = store.get_history("192.168.1.11:5002")
# 
#     print(f"Tong so tin voi Minh: {len(minh_history)} (Ky vong: 20)")
#     print(f"Tong so tin voi Lan: {len(lan_history)} (Ky vong: 5)")
#     print("\nVi du 2 dong tin nhan dau tien voi Minh:")
#     for m in minh_history[:2]:
#         print("  ", m.format_line(), f"[{m.timestamp}]")
# 
#     assert len(minh_history) == 20, "Loi kiem thu da luong voi Minh!"
#     assert len(lan_history) == 5, "Loi kiem thu da luong voi Lan!"
#     print("\n[THANH CONG] MessageStore ghi nhan an toan qua RLock.")
