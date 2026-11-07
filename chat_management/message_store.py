"""
Module: chat_management/message_store.py
Mục đích: Lưu trữ lịch sử tin nhắn của từng người dùng, đồng bộ an toàn qua RLock.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Bản ghi tin nhắn mới: (peer_id: str, message: ChatMessage)
    + Yêu cầu truy vấn lịch sử: (peer_id: str)
- Đầu ra (Output):
    + `append_message(peer_id, message) -> None`
    + `get_history(peer_id) -> list[ChatMessage]`
    + `clear_history(peer_id) -> None`
"""

