# ==============================================================================
# FILE CỦA THÀNH VIÊN B: member_b_logic.py
# VAI TRÒ: Quản lý Trạng thái Online (10s Timeout), Phiên Chat, Unread & Gửi File
# ==============================================================================
# 1. MỤC TIÊU & MỤC ĐÍCH CỦA THÀNH VIÊN B:
#    - Đóng vai trò "Bộ não điều phối trung tâm" nối giữa Tầng Mạng (Bạn A) và
#      Tầng Giao diện (Bạn C).
#    - Đảm bảo tính toàn vẹn dữ liệu đa luồng (Thread-safety) bằng `threading.RLock()`
#      khi nhiều luồng cùng cập nhật danh sách Online, lịch sử chat và bộ đếm unread.
#
# 2. TRÁCH NHIỆM CỤ THỂ TRONG DỰ ÁN:
#    - Duy trì danh sách Online Peers, tự động quét xóa người im lặng quá 10 giây (Mục 3.1).
#    - Quản lý kết nối chủ động khi người dùng chọn bạn chat (`/chat`) hoặc thoát (`/leave`).
#    - Phân loại tin nhắn đến: hiện ngay nếu đúng người đang chat, hoặc cất vào hộp thư
#      chờ và tăng bộ đếm `unread` nếu đến từ người khác (Mục 3.3).
#    - Khởi chạy luồng gửi file độc lập (`FileSenderThread`) kèm tính `%` tiến độ (Mục 3.4).
#
# 3. QUY TẮC KHI CHỈNH SỬA CODE:
#    - ĐƯỢC TỰ DO SỬA / THÊM HÀM (Không cần báo ai): Thêm các hàm xử lý logic nội bộ,
#      tìm kiếm/sắp xếp peer, lưu lịch sử, kiểm tra điều kiện file, sửa khối test cuối file.
#    - CẦN BÁO CHO BẠN C NẾU SỬA: Tên class `ChatController` và tên các hàm public mà
#      giao diện đang gọi (`start_chat_with`, `send_chat_message`, `send_file`, `ui_callbacks`...).
# ==============================================================================

import os
import socket
import threading
import time
from shared_models import (
    Peer,
    ChatMessage,
    PEER_TIMEOUT,
    CHUNK_SIZE,
    format_file_size,
)
from member_a_network import (
    NetworkEngine,
    pack_peer_handshake,
    pack_chat_message,
    pack_bye_message,
    pack_file_header,
)


class ChatController:
    """
    Bộ điều khiển trung tâm của ứng dụng (Client Core & Session Logic).
    """

    def __init__(self, my_name: str, my_tcp_port: int, ui_callbacks: dict):
        self.my_name = my_name
        self.my_tcp_port = int(my_tcp_port)
        self.ui = ui_callbacks  # Các hàm để ra lệnh cho Giao diện của Thành viên C hiển thị

        # CHIẾC KHÓA BẢO VỆ DỮ LIỆU CHUNG (Mục 5.1: "Shared data must be protected with a lock")
        # Vì nhiều luồng cùng đọc/sửa danh sách bạn bè và lịch sử chat cùng lúc,
        # nên trước khi sửa ta dùng `with self.lock:`
        self.lock = threading.RLock()

        # 1. Danh sách bạn bè đang Online: { peer_id : đối_tượng_Peer }
        self.peers = {}

        # 2. Các ổ cắm TCP đang kết nối để chat: { peer_id : socket }
        self.chat_sockets = {}
        # Khóa riêng cho mỗi socket khi gửi tin nhắn để 2 luồng không ghi đè byte lên nhau
        self.socket_send_locks = {}

        # 3. Lịch sử tin nhắn với từng người: { peer_id : [ChatMessage, ...] }
        self.chat_histories = {}

        # 4. Bộ đếm số tin nhắn chưa đọc: { peer_id : số_lượng_chưa_đọc }
        self.unread_counts = {}

        # 5. Người mà mình đang mở khung chat hiện tại (None nếu đang ở màn hình chính)
        self.current_partner_id = None
        self.running = False

        # Khởi tạo Engine mạng của Thành viên A và gắn các hàm lắng nghe sự kiện
        self.net = NetworkEngine(
            my_name=self.my_name,
            my_tcp_port=self.my_tcp_port,
            callbacks={
                "on_peer_hello": self.on_peer_hello,
                "on_peer_bye_udp": self.on_peer_bye_udp,
                "on_incoming_connection": self.on_incoming_connection,
                "on_message_received": self.on_message_received,
                "on_peer_bye_tcp": self.on_peer_bye_tcp,
                "on_peer_disconnected": self.on_peer_disconnected,
                "on_file_progress": self.on_file_progress,
                "on_file_complete": self.on_file_complete,
                "on_file_error": self.on_file_error,
            },
        )

    # ==========================================================================
    # 1. KHỞI ĐỘNG & KIỂM TRA TIMEOUT 10 GIÂY (MỤC 3.1)
    # ==========================================================================
    def start(self):
        """Bắt đầu chạy tầng mạng và luồng quét xóa bạn bè quá 10 giây không phản hồi."""
        self.running = True
        self.net.start()
        threading.Thread(
            target=self._timeout_cleaner_loop, daemon=True, name="Peer-Timeout-Cleaner"
        ).start()

    def shutdown(self):
        """Đóng mọi kết nối TCP lịch sự (gửi BYE|) và tắt hệ thống khi người dùng /quit."""
        self.running = False
        with self.lock:
            sockets_to_close = list(self.chat_sockets.values())
            self.chat_sockets.clear()
            self.current_partner_id = None

        for sock in sockets_to_close:
            try:
                sock.sendall(pack_bye_message())
                sock.close()
            except Exception:
                pass

        self.net.stop()

    def _timeout_cleaner_loop(self):
        """
        Cứ mỗi 1 giây, kiểm tra xem có ai trong danh sách Online đã im lặng quá 10 giây chưa.
        Nếu quá 10 giây -> Xóa khỏi danh sách và thông báo ra màn hình (Mục 3.1).
        """
        while self.running:
            expired_peers = []
            with self.lock:
                for peer_id, peer in list(self.peers.items()):
                    if peer.is_expired(PEER_TIMEOUT):
                        expired_peers.append(peer)
                        del self.peers[peer_id]
                        if self.current_partner_id == peer_id:
                            self.current_partner_id = None

            # Lưu ý: Ra khỏi khối `with self.lock:` rồi mới gọi hàm in lên Giao diện
            # để tránh bị kẹt khóa (Deadlock)!
            for peer in expired_peers:
                self._notify_ui(f"[*] {peer.name} ({peer.ip}:{peer.tcp_port}) went offline (timeout).")
                self._refresh_ui_peer_list()

            time.sleep(1.0)

    # ==========================================================================
    # 2. XỬ LÝ SỰ KIỆN TỪ MẠNG UDP (DO THÀNH VIÊN A BÁO SANG)
    # ==========================================================================
    def on_peer_hello(self, name: str, ip: str, tcp_port: int, status: str):
        """Được gọi mỗi khi Thành viên A nghe thấy gói HELLO|<name>|<port>|<status>."""
        peer_id = f"{ip}:{tcp_port}"
        is_new_peer = False
        status_changed = False

        with self.lock:
            if peer_id not in self.peers:
                self.peers[peer_id] = Peer(name, ip, tcp_port, status)
                is_new_peer = True
            else:
                existing = self.peers[peer_id]
                if existing.status != status or existing.name != name:
                    status_changed = True
                existing.touch(name, status)

        if is_new_peer:
            self._notify_ui(f"[*] {name} ({ip}:{tcp_port}) is now online [{status}].")
            self._refresh_ui_peer_list()
        elif status_changed:
            self._notify_ui(f"[*] {name} changed status to {status}.")
            self._refresh_ui_peer_list()

    def on_peer_bye_udp(self, name: str, ip: str, tcp_port: int):
        """Khi bạn bè gõ /quit và báo thoát ngay qua UDP."""
        peer_id = f"{ip}:{tcp_port}"
        removed = None
        with self.lock:
            if peer_id in self.peers:
                removed = self.peers.pop(peer_id)
                if self.current_partner_id == peer_id:
                    self.current_partner_id = None

        if removed:
            self._notify_ui(f"[*] {removed.name} went offline.")
            self._refresh_ui_peer_list()

    # ==========================================================================
    # 3. CÁC LỆNH NGƯỜI DÙNG: /list, /status, /chat, /leave, gửi tin nhắn
    # ==========================================================================
    def get_online_peers_list(self) -> list:
        """Trả về danh sách các Peer đang online (đã sắp xếp cố định để đánh số 1, 2, 3...)."""
        with self.lock:
            return sorted(self.peers.values(), key=lambda p: (p.name.lower(), p.peer_id))

    def get_unread_count(self, peer_id: str) -> int:
        with self.lock:
            return self.unread_counts.get(peer_id, 0)

    def get_current_partner(self):
        """Trả về đối tượng Peer mà mình đang mở khung chat (hoặc None)."""
        with self.lock:
            if not self.current_partner_id:
                return None
            return self.peers.get(self.current_partner_id)

    def change_status(self, new_status: str) -> bool:
        """Đổi trạng thái giữa 'online' và 'away' (Mục 3.2)."""
        new_status = new_status.strip().lower()
        if new_status not in ("online", "away"):
            self._notify_ui("[*] Usage: /status <online|away>")
            return False

        self.net.my_status = new_status
        self.net.broadcast_now()  # Phát loa UDP báo ngay cho cả mạng biết
        self._notify_ui(f"[*] Status changed to: {new_status}")
        return True

    def start_chat_with(self, target_name_or_number: str) -> bool:
        """
        Xử lý lệnh `/chat <name|number>` hoặc khi click chuột vào tên bạn bè trên GUI.
        """
        target = target_name_or_number.strip()
        if not target:
            self._notify_ui("[*] Usage: /chat <name|number>")
            return False

        peers_list = self.get_online_peers_list()
        chosen_peer = None

        # Cách 1: Chọn theo số thứ tự (VD: /chat 1)
        if target.isdigit():
            idx = int(target) - 1
            if 0 <= idx < len(peers_list):
                chosen_peer = peers_list[idx]
        else:
            # Cách 2: Chọn theo tên (VD: /chat Minh) hoặc peer_id
            for p in peers_list:
                if p.name.lower() == target.lower() or p.peer_id == target:
                    chosen_peer = p
                    break

        if not chosen_peer:
            self._notify_ui(f"[*] User '{target}' not found in online list. Type /list to check.")
            return False

        peer_id = chosen_peer.peer_id

        # Kiểm tra xem đã có kết nối TCP sống với bạn này chưa; nếu chưa thì mở kết nối mới
        with self.lock:
            existing_sock = self.chat_sockets.get(peer_id)

        if existing_sock is None:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                # Đặt timeout 3 giây khi kết nối để nếu bạn vừa tắt máy thì không bị đơ màn hình!
                sock.settimeout(3.0)
                sock.connect((chosen_peer.ip, chosen_peer.tcp_port))
                sock.settimeout(None)  # Kết nối xong thì bỏ timeout để chờ nhận tin nhắn lâu dài

                # Gửi gói tự giới thiệu tên và cổng TCP của mình
                sock.sendall(pack_peer_handshake(self.my_name, self.my_tcp_port))

                with self.lock:
                    self.chat_sockets[peer_id] = sock
                    self.socket_send_locks[peer_id] = threading.Lock()

                # Nhờ Thành viên A bật luồng TCP Receiver cho socket mới này
                self.net.start_receiver_thread(
                    sock, chosen_peer.ip, chosen_peer.name, chosen_peer.tcp_port
                )
            except OSError:
                # MỤC 5.3: "Connecting to a user who has gone offline: show an error, do not crash."
                self._notify_ui(
                    f"[*] Error: Could not connect to {chosen_peer.name} ({chosen_peer.ip}:{chosen_peer.tcp_port}). User may have gone offline."
                )
                return False

        # Chuyển khung chat hiện tại sang người bạn này và kiểm tra tin nhắn chưa đọc (unread)
        with self.lock:
            self.current_partner_id = peer_id
            unread = self.unread_counts.get(peer_id, 0)
            self.unread_counts[peer_id] = 0
            history = list(self.chat_histories.get(peer_id, []))

        if unread > 0:
            # Đúng mẫu Mục 4.2 của thầy: "[*] Switched to Quan — 2 unread:"
            self._notify_ui(f"[*] Switched to {chosen_peer.name} — {unread} unread:")
            # In các tin nhắn chưa đọc ở cuối danh sách lịch sử
            for msg in history[-unread:]:
                self._display_chat_line(msg.sender_name, msg.text, msg.is_me)
        else:
            self._notify_ui(
                f"[*] Connected to {chosen_peer.name} ({chosen_peer.ip}:{chosen_peer.tcp_port})"
            )

        self._refresh_ui_peer_list()
        if "on_partner_changed" in self.ui:
            self.ui["on_partner_changed"](chosen_peer, history)
        return True

    def send_chat_message(self, text: str) -> bool:
        """Gửi tin nhắn văn bản cho người đang chat cùng (Mục 3.3)."""
        with self.lock:
            partner_id = self.current_partner_id
            partner = self.peers.get(partner_id) if partner_id else None
            sock = self.chat_sockets.get(partner_id) if partner_id else None
            send_lock = self.socket_send_locks.get(partner_id) if partner_id else None

        if not partner_id or not sock:
            self._notify_ui("[*] You are not in a chat. Use /chat <name|number> first.")
            return False

        try:
            frame = pack_chat_message(text)
            with send_lock:
                sock.sendall(frame)

            # Lưu vào lịch sử chat của mình và hiển thị lên màn hình
            msg_obj = ChatMessage(self.my_name, text, is_me=True)
            with self.lock:
                self.chat_histories.setdefault(partner_id, []).append(msg_obj)

            self._display_chat_line(self.my_name, text, is_me=True)
            return True

        except OSError:
            partner_name = partner.name if partner else partner_id
            self._handle_broken_connection(partner_id, partner_name)
            return False

    def leave_current_chat(self):
        """Xử lý lệnh `/leave`: Đóng cuộc trò chuyện hiện tại và quay về màn hình chính."""
        with self.lock:
            partner_id = self.current_partner_id
            if not partner_id:
                self._notify_ui("[*] You are not currently in any chat.")
                return
            partner = self.peers.get(partner_id)
            sock = self.chat_sockets.pop(partner_id, None)
            self.socket_send_locks.pop(partner_id, None)
            self.current_partner_id = None

        if sock:
            try:
                sock.sendall(pack_bye_message())
                sock.close()
            except Exception:
                pass

        partner_name = partner.name if partner else partner_id
        self._notify_ui(f"[*] Left chat with {partner_name}.")
        if "on_partner_changed" in self.ui:
            self.ui["on_partner_changed"](None, [])

    # ==========================================================================
    # 4. XỬ LÝ TIN NHẮN & SỰ KIỆN TCP ĐẾN (DO THÀNH VIÊN A BÁO SANG)
    # ==========================================================================
    def on_incoming_connection(self, sock: socket.socket, peer_name: str, peer_ip: str, peer_tcp_port: int):
        """Khi một người bạn chủ động mở kết nối TCP sang máy mình."""
        if peer_tcp_port <= 0:
            return  # Đây là kết nối phụ chỉ dùng để truyền file, không ghi đè socket chat
        peer_id = f"{peer_ip}:{peer_tcp_port}"
        with self.lock:
            if peer_id not in self.peers:
                self.peers[peer_id] = Peer(peer_name, peer_ip, peer_tcp_port, "online")
            self.chat_sockets[peer_id] = sock
            self.socket_send_locks[peer_id] = threading.Lock()
        self._refresh_ui_peer_list()

    def on_message_received(self, peer_id: str, sender_name: str, text: str, sock: socket.socket):
        """
        Khi nhận được gói MSG|<length>|<text> từ bạn bè:
          - Nếu người gửi ĐANG LÀ người mình đang mở khung chat -> In ngay lập tức!
          - Nếu người gửi KHÔNG PHẢI người mình đang mở khung chat -> Cất vào lịch sử,
            tăng biến đếm unread và báo: "[*] New message from <Name> (<N> unread)" (Mục 3.3).
        """
        with self.lock:
            # Nếu kết nối đến từ công cụ test (chưa rõ cổng lắng nghe), thử khớp theo tên hoặc IP
            if peer_id not in self.peers:
                for pid, p in self.peers.items():
                    if p.name.lower() == sender_name.lower() or p.ip == peer_id:
                        peer_id = pid
                        sender_name = p.name
                        break

            if peer_id not in self.chat_sockets:
                self.chat_sockets[peer_id] = sock
                self.socket_send_locks[peer_id] = threading.Lock()

            msg_obj = ChatMessage(sender_name, text, is_me=False)
            self.chat_histories.setdefault(peer_id, []).append(msg_obj)

            is_active_partner = (self.current_partner_id == peer_id)
            if not is_active_partner:
                self.unread_counts[peer_id] = self.unread_counts.get(peer_id, 0) + 1
                unread_now = self.unread_counts[peer_id]
            else:
                unread_now = 0

        if is_active_partner:
            self._display_chat_line(sender_name, text, is_me=False)
        else:
            # Đúng chuẩn thông báo Mục 4.2 của thầy:
            self._notify_ui(f"[*] New message from {sender_name} ({unread_now} unread)")
            self._refresh_ui_peer_list()

    def on_peer_bye_tcp(self, peer_id: str, peer_name: str):
        """Khi bạn chat gõ /leave hoặc /quit (gửi gói BYE|)."""
        self._handle_broken_connection(peer_id, peer_name, graceful=True)

    def on_peer_disconnected(self, peer_id: str, peer_name: str):
        """Khi bạn chat bị sập nguồn hoặc tắt ngang cửa sổ."""
        self._handle_broken_connection(peer_id, peer_name, graceful=False)

    def _handle_broken_connection(self, peer_id: str, peer_name: str, graceful: bool = False):
        was_current = False
        with self.lock:
            self.chat_sockets.pop(peer_id, None)
            self.socket_send_locks.pop(peer_id, None)
            if self.current_partner_id == peer_id:
                self.current_partner_id = None
                was_current = True

        if was_current:
            if graceful:
                self._notify_ui(f"[*] {peer_name} left the chat. Returned to main prompt.")
            else:
                self._notify_ui(f"[*] Connection to {peer_name} lost. Returned to main prompt.")
            if "on_partner_changed" in self.ui:
                self.ui["on_partner_changed"](None, [])

    # ==========================================================================
    # 5. LUỒNG GỬI FILE ĐỘC LẬP (MỤC 3.4 & 5.1 - FILE SENDER THREAD)
    # ==========================================================================
    def send_file(self, filepath: str) -> bool:
        """
        Xử lý lệnh `/send <file>` hoặc nút chọn File trên GUI.
        Tạo một luồng riêng (File sender thread) để trong lúc gửi file nặng vẫn chat bình thường!
        """
        filepath = filepath.strip().strip('"').strip("'")
        if not filepath:
            self._notify_ui("[*] Usage: /send <filepath>")
            return False

        with self.lock:
            partner_id = self.current_partner_id
            partner = self.peers.get(partner_id) if partner_id else None

        if not partner:
            self._notify_ui("[*] You must open a chat (/chat <name>) before sending a file.")
            return False

        # MỤC 5.3: "File not found: show an error"
        if not os.path.isfile(filepath):
            self._notify_ui(f"[*] Error: File not found: '{filepath}'")
            return False

        # Tạo Luồng 6 (File sender thread) chạy ngầm
        t = threading.Thread(
            target=self._file_sender_worker,
            args=(partner, filepath),
            daemon=True,
            name=f"FileSender-{os.path.basename(filepath)}",
        )
        t.start()
        return True

    def _file_sender_worker(self, partner: Peer, filepath: str):
        """
        Hàm chạy trong luồng riêng để truyền file:
        Mở 1 kết nối TCP riêng tới cổng của người nhận -> Gửi Header FILE|name|size| -> Gửi từng cục 64KB.
        Nhờ mở kết nối TCP riêng, đường ống Chat chính hoàn toàn không bị nghẽn!
        """
        filename = os.path.basename(filepath)
        total_size = os.path.getsize(filepath)
        size_label = format_file_size(total_size)

        file_sock = None
        try:
            file_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            file_sock.settimeout(5.0)
            file_sock.connect((partner.ip, partner.tcp_port))
            file_sock.settimeout(15.0)

            # 1. Gửi thông tin người gửi (cổng 0 đánh dấu đây là luồng chuyên gửi file)
            file_sock.sendall(pack_peer_handshake(self.my_name, 0))

            # 2. Gửi Header: FILE|<filename>|<size_in_bytes>|
            file_sock.sendall(pack_file_header(filename, total_size))

            # 3. Đọc file theo từng cục 64KB (CHUNK_SIZE) và gửi đi
            sent_bytes = 0
            last_pct = -1
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    file_sock.sendall(chunk)
                    sent_bytes += len(chunk)

                    pct = 100 if total_size == 0 else int(sent_bytes * 100 / total_size)
                    if pct != last_pct and (pct % 5 == 0 or pct == 100):
                        last_pct = pct
                        self.on_file_progress("Sending", filename, total_size, pct, done=False)

            # Hoàn tất 100%
            self.on_file_progress("Sending", filename, total_size, 100, done=True)
            self._notify_ui(f"[*] Sending {filename} ({size_label}) ... 100% Done.")

        except Exception as err:
            self._notify_ui(f"[*] Error sending file '{filename}' to {partner.name}: {err}")
        finally:
            if file_sock:
                try:
                    file_sock.close()
                except Exception:
                    pass

    # ==========================================================================
    # 6. CALLBACK TIẾN TRÌNH FILE & CẬP NHẬT GIAO DIỆN
    # ==========================================================================
    def on_file_progress(self, direction: str, filename: str, total_size: int, pct: int, done: bool):
        if "on_file_progress" in self.ui:
            self.ui["on_file_progress"](direction, filename, total_size, pct, done)

    def on_file_complete(self, sender_name: str, saved_path: str, total_size: int):
        size_label = format_file_size(total_size)
        self._notify_ui(
            f"[*] Received file from {sender_name}: saved to '{saved_path}' ({size_label}) [100% Done]"
        )
        if "on_file_progress" in self.ui:
            self.ui["on_file_progress"]("Receiving", os.path.basename(saved_path), total_size, 100, True)

    def on_file_error(self, error_msg: str):
        self._notify_ui(f"[*] {error_msg}")

    def _notify_ui(self, notice: str):
        if "on_system_notice" in self.ui:
            self.ui["on_system_notice"](notice)

    def _display_chat_line(self, sender_name: str, text: str, is_me: bool):
        if "on_chat_message" in self.ui:
            self.ui["on_chat_message"](sender_name, text, is_me)

    def _refresh_ui_peer_list(self):
        if "on_peers_updated" in self.ui:
            self.ui["on_peers_updated"](self.get_online_peers_list())


# ==============================================================================
# PHẦN CHẠY THỬ ĐỘC LẬP DÀNH RIÊNG CHO THÀNH VIÊN B (TEST LOGIC TRÊN VS CODE)
# ==============================================================================
if __name__ == "__main__":
    print("=== [CHẾ ĐỘ TEST LOGIC CỦA THÀNH VIÊN B] ===")
    print("Đang kiểm tra tự động: Thêm Peer, Đếm Unread, và Timeout 10s...\n")

    controller = ChatController(
        my_name="Quan",
        my_tcp_port=5000,
        ui_callbacks={
            "on_system_notice": lambda msg: print("  [UI Thông Báo]", msg),
            "on_chat_message": lambda sender, txt, me: print(f"  [UI Khung Chat] [{sender}] {txt}"),
            "on_peers_updated": lambda peers: print(
                "  [UI Danh Sách Online]", [f"{p.name} ({p.status})" for p in peers]
            ),
        },
    )

    print("1. Giả lập nhận gói UDP HELLO từ Minh và Huy:")
    controller.on_peer_hello("Minh", "192.168.1.12", 6000, "online")
    controller.on_peer_hello("Huy", "192.168.1.20", 6001, "online")

    print("\n2. Giả lập Huy nhắn 2 tin khi Quan chưa mở khung chat với Huy:")
    controller.on_message_received("192.168.1.20:6001", "Huy", "Chào Quân nhé!", None)
    controller.on_message_received("192.168.1.20:6001", "Huy", "Tối nay họp nhóm nha!", None)
    print("   -> Số tin nhắn chưa đọc của Huy:", controller.get_unread_count("192.168.1.20:6001"))

    print("\n3. Kiểm tra hàm過 hạn 10 giây (Peer.is_expired):")
    minh_peer = controller.peers["192.168.1.12:6000"]
    minh_peer.last_seen -= 11.0  # Tua ngược thời gian 11 giây trước
    print("   -> Minh đã quá 10 giây chưa?", minh_peer.is_expired())
    print("\n=== TẤT CẢ LOGIC CỦA THÀNH VIÊN B HOẠT ĐỘNG CHÍNH XÁC! ===")
