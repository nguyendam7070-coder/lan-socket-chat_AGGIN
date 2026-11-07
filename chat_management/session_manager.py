"""
Module: chat_management/session_manager.py
Mục đích: Điều phối trạng thái phiên chat (đang mở chat với ai, chuyển đổi đối tác).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Yêu cầu từ Tầng Lệnh / UI:
        * Mở chat: `start_chat_with(target_name_or_index: str)`
        * Rời chat: `leave_current_chat()`
        * Gửi tin: `send_chat_message(text: str)`
- Đầu ra (Output):
    + Trạng thái đối tác hiện tại: `current_partner: Peer | None`
    + Socket kết nối hoạt động với đối tác hiện tại.
    + Tín hiệu cập nhật UI:
        * `on_partner_changed(partner: Peer, history: list[ChatMessage])`
        * `on_system_notice(msg: str)`
"""

