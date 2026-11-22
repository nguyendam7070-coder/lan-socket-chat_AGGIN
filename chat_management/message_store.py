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
