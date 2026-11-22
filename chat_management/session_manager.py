"""
Module: chat_management/session_manager.py
Mục đích: Điều phối trạng thái phiên chat (đang mở chat với ai, chuyển đổi đối tác).

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`, `core_common.models`, `network_framing.protocol_packer`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `SessionManager`:
• `set_current_partner(partner: Optional[Peer]) -> None`
  - Thiết lập đối tác đang mở chat hiện tại, kích hoạt callback on_partner_changed.
• `get_current_partner() -> Optional[Peer]`
  - Lấy thông tin đối tác chat hiện tại.
• `start_chat_with(target_identifier: str, online_peers: List[Peer]) -> Optional[Peer]`
  - Mở chat với bạn bè theo tên, STT danh sách hoặc peer_id.
• `leave_current_chat() -> Optional[Peer]`
  - Rời khỏi phiên chat hiện tại và quay về sảnh chờ.
• `send_chat_message(sock: Optional[socket.socket], text: str) -> Optional[ChatMessage]`
  - Đóng gói tin nhắn văn bản, gửi qua socket và trả về ChatMessage để lưu lịch sử.
• `handle_incoming_message(peer_id: str, sender_name: str, text: str) -> ChatMessage`
  - Tiếp nhận tin nhắn gửi tới từ luồng TCP, đóng gói thành ChatMessage.
• `handle_peer_disconnected(peer_id: str) -> None`
  - Xử lý khi đối tác hiện tại bị ngắt kết nối hoặc gửi BYE.
"""
