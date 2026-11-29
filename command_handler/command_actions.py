"""
Module: command_handler/command_actions.py
Mục đích: Thực thi logic chi tiết của 7 câu lệnh điều khiển hệ thống.

Thư viện cần dùng (Imports):
- `os`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `handle_list(tracker: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /list: In danh sách bạn bè online kèm STT, Tên, IP:Port và trạng thái.
• `handle_chat(args: List[str], session_manager: Any, tracker: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /chat <tên|STT>: Mở phiên trò chuyện với người được chỉ định.
• `handle_send(args: List[str], session_manager: Any, file_sender_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /send <file>: Kích hoạt gửi file tới đối tác đang chat qua file_sender.py.
• `handle_leave(session_manager: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /leave: Rời khỏi phiên chat hiện tại về sảnh chờ.
• `handle_status(args: List[str], change_status_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /status <online|away>: Cập nhật trạng thái bản thân và phát lại broadcast.
• `handle_help(print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /help: Hiển thị hướng dẫn cú pháp 7 lệnh chuẩn.
• `handle_quit(quit_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /quit: Dừng toàn bộ luồng và thoát chương trình an toàn.
"""

import os
from typing import Callable, Optional, Any, List

def handle_list(
  tracker: Any,
  print_callback: Callable[[str], None]) -> None:
  """Xử lý lệnh /list: lấy danh sách bạn bè đang online từ tracker và in bảng STT, Tên, IP, Port, trạng thái."""
  peers = tracker.get_online_peers() if hasattr(tracker, "get_online_peers") else []
  if not peers:
    print_callback("[Hệ thống] Hiện không có bạn bè nào đang online.")
    return

  lines = [
    "========== DANH SÁCH BẠN BÈ ĐANG ONLINE ==========",
    f"{'STT':<5}{'Tên':<15}{'Địa chỉ IP':<18}{'Port TCP':<10}{'Trạng thái'}"
  ]

  for idx, peer in enumerate(peers, start=1):
    status_icon = "🟢" if peer.status.lower() == "online" else "🟡"
    lines.append(f"{idx:<5}{peer.name:<15}{peer.ip:<18}{peer.tcp_port:<10}{status_icon}")

  lines.append("💡 Gõ '/chat <STT hoặc Tên>' để bắt đầu trò chuyện.")
  print_callback("\n".join(lines))



def handle_chat(
    args: List[str],
    session_manager: Any,
    tracker: Any,
    print_callback: Callable[[str], None]
) -> None:
  """Xử lý lệnh /chat <STT|Tên>: lấy danh sách peer online và mở phiên trò chuyện với đối tác khớp từ khóa."""
  if not args:
    print_callback("[Lỗi] Thiếu tham số \nCú pháp: /chat <STT hoặc Tên>")
    return

  target_identifier = " ".join(args).strip()
  online_peers = tracker.get_online_peers() if hasattr(tracker, "get_online_peers") else []

  target_peer = session_manager.start_chat_with(target_identifier, online_peers)
  if target_peer:
    print_callback(f"[Hệ thống] Đã mở cuộc trò chuyện với {target_peer.name} ({target_peer.ip}:{target_peer.tcp_port}).")
  else:
    print_callback(f"Không tìm thấy bạn bè nào khớp. Hãy gõ /list để xem danh sách.")





def handle_send(
      args: List[str],
      session_manager: Any, 
      file_sender_callback: Callable[[str, str, int], None],
      print_callback: Callable[[str], None]
) -> None:
  """Xử lý lệnh /send <file>: kiểm tra đối tác đang chat, file tồn tại và khác rỗng rồi gọi callback gửi file."""
  if not args:
      print_callback("[Lỗi] Thiếu đường dẫn file! Cú pháp: /send <đường_dẫn_tệp_tin>")
      return

  current_partner = session_manager.get_current_partner()
  if not current_partner:
      print_callback("[Lỗi] Chưa có người nhận!")
      return

  filepath = " ".join(args).strip().strip('"').strip("'")

  if not os.path.isfile(filepath):
      print_callback(f"[Lỗi] Tệp tin không tồn tại!")
      return

  filename = os.path.basename(filepath)
  file_size = os.path.getsize(filepath)


  if file_size == 0:
      print_callback("[Lỗi] Tệp tin rỗng")
      return


  print_callback(f"[Hệ thống] Bắt đầu gửi file '{filename}'  tới {current_partner.name}...")
  file_sender_callback(filepath, current_partner.ip, current_partner.tcp_port)


def handle_leave(
      session_manager: Any,
      print_callback: Callable[[str],None],
) -> None:
  """Xử lý lệnh /leave: thoát phiên trò chuyện hiện tại qua session_manager và thông báo kết quả."""

  left_peer = session_manager.leave_current_chat()
  if left_peer:
      print_callback(f"[Hệ thống] Đã rời khỏi đoạn chat với {left_peer.name}")

  else:
      print_callback(f"[Hệ thống] Hiện không có đoạn chat nào")

def handle_status(
      args: List[str],
      change_status_callback: Callable[[str], None],
      print_callback: Callable[[str], None],
) -> None:
  """Xử lý lệnh /status <online|away>: kiểm tra trạng thái hợp lệ rồi gọi callback cập nhật để phát UDP HELLO."""
  if not args:
    print_callback("[Lỗi] Thiếu trạng thái! \nCú pháp: /status <online|away>")
    return

  new_status = args[0].strip().lower()
  if new_status not in ("online", "away"):
    print_callback("[Lỗi] Trạng thái không hợp lệ! Chỉ chấp nhận 'online' hoặc 'away'.")
    return

  change_status_callback(new_status)
  icon = "🟢" if new_status == "online" else "🟡"
  print_callback(f"[Hệ thống] Đã cập nhật trạng thái thành: {icon} {new_status}")


def handle_help(
      print_callback: Callable[[str], None],
) -> None:
   """Xử lý lệnh /help: in bảng hướng dẫn cú pháp 7 lệnh điều khiển hệ thống qua print_callback."""
   help_text = ("=================== HƯỚNG DẪN CÁC CÂU LỆNH HỆ THỐNG ===================\n"
        "  /list                 : Xem danh sách bạn bè online kèm STT, Tên, IP, Trạng thái\n"
        "  /chat <tên|STT>       : Bắt đầu cuộc trò chuyện với bạn bè theo tên hoặc STT\n"
        "  /send <đường_dẫn>     : Gửi tệp tin cho người đang trò chuyện cùng\n"
        "  /leave                : Rời khỏi cuộc trò chuyện hiện tại về sảnh chờ\n"
        "  /status <online|away> : Thay đổi trạng thái hiển thị của bản thân trên mạng LAN\n"
        "  /help                 : Xem bảng hướng dẫn cú pháp các câu lệnh này\n"
        "  /quit                 : Đóng mọi kết nối và thoát khỏi chương trình\n"
        "========================================================================"
    )
   print_callback(help_text)

def handle_quit(
      quit_callback: Callable[[], None],
      print_callback: Callable[[str], None]
) -> None:
   """Xử lý lệnh /quit: thông báo ngắt kết nối và gọi quit_callback để đóng toàn bộ luồng rồi thoát."""

   print_callback("[Hệ thống] Đang ngắt kết nối...")
   quit_callback()

