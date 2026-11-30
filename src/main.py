# main.py
import sys
import os
import argparse
import json
import logging
import re
import signal
import socket
import threading
from typing import Any, Callable, List, Optional, Tuple


# Bộ điều phối trung gian kết nối PeerTracker, SessionManager, MockController và UI
class _AppController:
    def __init__(
        self,
        my_name: str,
        my_port: int,
        tracker: Any,
        session: Any,
        mock_ctrl: Any = None,
        cleanup_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        """Khởi tạo bộ điều phối trung tâm gắn PeerTracker, SessionManager, MockController (nếu có) và hàm dọn dẹp thoát app."""
        self.my_name = my_name
        self.my_port = my_port
        self.tracker = tracker
        self._session = session
        self._mock_ctrl = mock_ctrl
        self._cleanup_callback = cleanup_callback
        self.status = "online"
        self.actions_handler = self
        self.session_manager = self
        self._on_message: Optional[Callable[[str], None]] = None
        self._on_notice: Optional[Callable[[str], None]] = None
        self._on_peers_updated: Optional[Callable[[List[Any]], None]] = None
        self._on_chat_obj: Optional[Callable[[Any], None]] = None
        self._on_file_progress: Optional[Callable[..., None]] = None

    def register_ui_callbacks(
        self,
        on_message: Optional[Callable[[str], None]] = None,
        on_notice: Optional[Callable[[str], None]] = None,
        on_peers_updated: Optional[Callable[[List[Any]], None]] = None,
        on_chat_obj: Optional[Callable[[Any], None]] = None,
        on_file_progress: Optional[Callable[..., None]] = None,
    ) -> None:
        """Đăng ký các hàm callback của giao diện (GUI hoặc CLI) để nhận tin nhắn, thông báo, danh sách peer và tiến độ file."""
        self._on_message = on_message
        self._on_notice = on_notice
        self._on_peers_updated = on_peers_updated
        self._on_chat_obj = on_chat_obj
        self._on_file_progress = on_file_progress

    def _emit_notice(self, text: str) -> None:
        """Đẩy chuỗi thông báo hệ thống lên giao diện thông qua callback _on_notice."""
        if self._on_notice:
            self._on_notice(text)

    def get_status(self) -> str:
        """Trả về trạng thái hiện tại của bản thân ('online' hoặc 'away') để UDP Broadcaster phát đi."""
        return self.status

    def set_status(self, new_status: str) -> None:
        """Chuẩn hóa và cập nhật trạng thái bản thân nếu thuộc 'online' hoặc 'away'."""
        normalized = new_status.strip().lower()
        if normalized in ("online", "away"):
            self.status = normalized

    def get_unread_counts(self) -> dict:
        """Lấy bảng thống kê {peer_id: số_tin_chưa_đọc} từ UnreadTracker của phiên chat."""
        if self._session and hasattr(self._session, "unread_tracker"):
            return self._session.unread_tracker.get_all_unread()
        return {}

    def on_peers_changed(self, peers: List[Any]) -> None:
        """Thông báo cho giao diện vẽ lại danh sách bạn bè mỗi khi danh bạ PeerTracker thay đổi."""
        if self._on_peers_updated:
            self._on_peers_updated(peers)

    def on_peer_offline(self, peer: Any) -> None:
        """Xử lý khi có peer quá timeout offline: báo SessionManager rời phiên (nếu đang chat với peer đó) và thông báo UI."""
        if self._session and hasattr(self._session, "handle_peer_disconnected"):
            self._session.handle_peer_disconnected(peer.peer_id)
        self._emit_notice(f"[Hệ thống] {peer.name} ({peer.peer_id}) đã offline.")

    def on_chat_message(self, msg: Any) -> None:
        """Chuyển đối tượng ChatMessage lên GUI (_on_chat_obj) hoặc dạng dòng chữ lên CLI (_on_message)."""
        if self._on_chat_obj:
            self._on_chat_obj(msg)
        elif self._on_message:
            self._on_message(msg.format_line())

    def on_unread_notification(self, sender_name: str, peer_id: str, count: int, preview: str) -> None:
        """Định dạng nội dung xem trước tin nhắn mới từ người khác, báo thông báo và làm mới badge chưa đọc trên danh sách peer."""
        from core_common.emoji_text import format_unread_preview
        formatted = format_unread_preview(preview)
        self._emit_notice(f"[*] Tin nhắn mới từ {sender_name} ({count} chưa đọc): {formatted}")
        if self._on_peers_updated and self.tracker:
            self._on_peers_updated(self.tracker.get_online_peers())

    def on_file_progress(
        self,
        direction: str,
        filename: str,
        total_bytes: int,
        current_bytes: int,
        pct: int,
        done: bool,
        peer_id: Optional[str] = None,
    ) -> None:
        """Cập nhật tiến độ truyền/nhận file lên thanh ProgressBar của GUI hoặc in log các mốc 25%, 50%, 75%, 100% trên CLI."""
        if self._on_file_progress:
            self._on_file_progress(direction, filename, total_bytes, pct, done, peer_id)
        elif done or pct in (25, 50, 75, 100):
            self._emit_notice(f"[{direction.upper()}] {filename} - {pct}%")

    def start_chat_with(self, target_identifier: str) -> Any:
        """Mở cuộc trò chuyện với peer khớp tên/STT/peer_id thông qua SessionManager và trả về Peer được chọn."""
        if self._session and self._session.start_chat_with(target_identifier):
            return self._session.current_partner
        return None

    def leave_current_chat(self) -> Any:
        """Rời phiên chat hiện tại qua SessionManager và trả về đối tượng Peer vừa ngắt phiên (nếu có)."""
        if self._session:
            old_partner = self._session.current_partner
            if self._session.leave_current_chat():
                return old_partner
        return None

    def send_chat_message(self, text: str) -> None:
        """Chuyển nội dung tin nhắn văn bản tới SessionManager để lưu lịch sử và gửi qua TCP."""
        if self._session:
            self._session.send_chat_message(text)

    def send_file(self, filepath: str) -> None:
        """Kiểm tra đối tác và tệp hợp lệ, lưu vào lịch sử chat rồi mở luồng FileSenderThread gửi file (hoặc giả lập khi chạy --mock)."""
        if self._mock_ctrl is not None:
            self._mock_ctrl.simulate_mock_file_send(filepath)
            return
        partner = self._session.current_partner if self._session else None
        if not partner:
            self._emit_notice("[Lỗi] Chưa chọn đối tác để gửi file.")
            return
        if not os.path.isfile(filepath):
            self._emit_notice(f"[Lỗi] Không tìm thấy tệp tin: {filepath}")
            return

        from ui_gui.media_helper import detect_media_type
        from file_transfer.file_sender import send_file_async

        file_size = os.path.getsize(filepath)
        media_type = detect_media_type(filepath)
        sent_recorded = {"done": False}

        def _on_progress(**kw: Any) -> None:
            if kw.get("done") and not sent_recorded["done"]:
                sent_recorded["done"] = True
                if self._session and hasattr(self._session, "add_outgoing_file"):
                    self._session.add_outgoing_file(filepath, file_size=file_size, msg_type=media_type)
            self.on_file_progress(**kw, peer_id=partner.peer_id)

        def _on_send_err(name: str, err: str) -> None:
            self._emit_notice(f"[Lỗi] Gửi file '{name}' thất bại: {err}")
            if self._session and hasattr(self._session, "handle_peer_disconnected"):
                self._session.handle_peer_disconnected(partner.peer_id)

        send_file_async(
            filepath=filepath,
            target_ip=partner.ip,
            target_port=partner.tcp_port,
            progress_callback=_on_progress,
            on_error=_on_send_err,
            sender_name=self.my_name,
            sender_tcp_port=self.my_port,
        )

    def handle_list(self) -> None:
        """Thực thi lệnh /list: tổng hợp danh sách bạn bè online kèm trạng thái và số tin chưa đọc để hiển thị."""
        peers = self.tracker.get_online_peers() if self.tracker else []
        if not peers:
            self._emit_notice("[Hệ thống] Hiện không có bạn bè nào đang online.")
            return
        unread = self.get_unread_counts()
        lines = ["=== DANH SÁCH BẠN BÈ ONLINE ==="]
        for idx, p in enumerate(peers, start=1):
            u = unread.get(p.peer_id, 0)
            badge = f" ({u} chưa đọc)" if u > 0 else ""
            lines.append(f"  {idx}. {p.name} ({p.ip}:{p.tcp_port}) [{p.status}]{badge}")
        self._emit_notice("\n".join(lines))

    def handle_chat(self, target: str) -> None:
        """Thực thi lệnh /chat <target> bằng cách gọi start_chat_with."""
        self.start_chat_with(target)

    def handle_send(self, filepath: str) -> None:
        """Thực thi lệnh /send <filepath>: làm sạch dấu ngoặc quanh đường dẫn rồi gọi send_file."""
        clean = filepath.strip().strip('"').strip("'")
        if not clean:
            self._emit_notice("[Lỗi] Thiếu đường dẫn file. Cú pháp: /send <đường_dẫn>")
            return
        self.send_file(clean)

    def handle_leave(self) -> None:
        """Thực thi lệnh /leave để rời khỏi cuộc trò chuyện hiện tại."""
        self.leave_current_chat()

    def handle_status(self, new_status: str) -> None:
        """Thực thi lệnh /status <online|away>: kiểm tra hợp lệ, cập nhật trạng thái và thông báo UI."""
        if new_status not in ("online", "away"):
            self._emit_notice("[Lỗi] Cú pháp: /status <online|away>")
            return
        self.set_status(new_status)
        self._emit_notice(f"[Hệ thống] Đã chuyển trạng thái sang: {new_status}")

    def handle_help(self) -> None:
        """Thực thi lệnh /help để in hướng dẫn cú pháp các câu lệnh hệ thống."""
        self._emit_notice(
            "Các lệnh hỗ trợ:\n"
            "  /list                 : Danh sách bạn bè online\n"
            "  /chat <tên|STT>       : Bắt đầu chat với bạn bè\n"
            "  /send <đường_dẫn>     : Gửi file cho đối tác hiện tại\n"
            "  /leave                : Rời phiên chat hiện tại\n"
            "  /status <online|away> : Đổi trạng thái hiển thị\n"
            "  /help                 : Xem hướng dẫn lệnh\n"
            "  /quit                 : Thoát chương trình"
        )

    def handle_quit(self) -> None:
        """Thực thi lệnh /quit: thông báo ngắt kết nối và gọi shutdown() dọn dẹp tài nguyên."""
        self._emit_notice("[Hệ thống] Đang ngắt kết nối và thoát...")
        self.shutdown()

    def shutdown(self) -> None:
        """Kích hoạt _cleanup_callback để đóng socket và dừng các luồng nền an toàn khi thoát."""
        if self._cleanup_callback:
            self._cleanup_callback()


# Tiếp nhận tham số CLI: --name, --port, --cli, --mock
def parse_arguments() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh (--name, --port, --cli, --mock) và kiểm tra hợp lệ cổng TCP (1..65535)."""
    parser = argparse.ArgumentParser(description="LAN Chat & File Sharing")
    parser.add_argument("--name", type=str, default=None, help="Tên hiển thị trên mạng LAN")
    parser.add_argument("--port", type=int, default=None, help="Cổng TCP lắng nghe kết nối")
    parser.add_argument("--cli", action="store_true", help="Chạy giao diện dòng lệnh (Console CLI)")
    parser.add_argument("--mock", action="store_true", help="Chạy chế độ giả lập (Mock Mode)")
    args = parser.parse_args()
    args.name_provided = args.name is not None
    args.port_provided = args.port is not None
    if args.name is not None:
        args.name = args.name.strip() or "User"
    if args.port is not None and not (1 <= args.port <= 65535):
        parser.error("Tham số --port phải nằm trong khoảng 1..65535.")
    return args


def _get_app_data_dir() -> str:
    """Trả về thư mục gốc chứa dữ liệu ứng dụng (cạnh file .exe nếu đóng gói, hoặc cạnh main.py)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _is_tcp_port_available(port: int) -> bool:
    """Kiểm tra cổng TCP có đang rảnh để bind được hay không; trả True nếu chưa bị tiến trình khác chiếm."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("0.0.0.0", port))
        return True
    except OSError:
        return False
    finally:
        try:
            s.close()
        except OSError:
            pass


def _load_user_config(config_path: str) -> Optional[Tuple[str, int]]:
    """Đọc tên người dùng và cổng TCP đã lưu từ file JSON cấu hình; trả None nếu thiếu hoặc không hợp lệ."""
    if not os.path.isfile(config_path):
        return None
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None
        name = str(data.get("name", "")).strip()
        port = int(data.get("port", 0))
        if not name or not (1 <= port <= 65535):
            return None
        return (name, port)
    except Exception:
        return None


def _save_user_config(config_path: str, name: str, port: int) -> None:
    """Lưu tên người dùng và cổng TCP vào file JSON cấu hình để tự động nạp cho lần chạy sau."""
    try:
        parent = os.path.dirname(os.path.abspath(config_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump({"name": name, "port": int(port)}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _get_history_storage_path(my_name: str) -> str:
    """Tạo đường dẫn file JSON lưu lịch sử chat theo tên người dùng trong thư mục history/."""
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", my_name).strip(" .") or "User"
    return os.path.join(_get_app_data_dir(), "history", f"{safe}.json")


def _find_available_tcp_port(start_port: int = 49152, max_tries: int = 50) -> int:
    """Quét tuần tự từ start_port (tối đa max_tries cổng) để tìm một cổng TCP còn trống."""
    for p in range(start_port, min(65536, start_port + max_tries)):
        if _is_tcp_port_available(p):
            return p
    return start_port


def _prompt_gui_startup_config(default_name: str, default_port: int) -> Optional[Tuple[str, int]]:
    """Mở hộp thoại CustomTkinter cho phép nhập Tên hiển thị và Cổng TCP lúc khởi động khi chưa có cấu hình/tham số."""
    import customtkinter

    customtkinter.set_appearance_mode("system")
    dialog = customtkinter.CTk()
    dialog.title("LANMESS - Tham gia mạng LAN")
    dialog.geometry("360x240")
    dialog.resizable(False, False)

    result: Optional[Tuple[str, int]] = None

    title_lbl = customtkinter.CTkLabel(
        dialog,
        text="LANMESS",
        font=customtkinter.CTkFont(size=20, weight="bold"),
    )
    title_lbl.pack(pady=(18, 10))

    name_entry = customtkinter.CTkEntry(dialog, width=280, height=34, placeholder_text="Tên hiển thị")
    name_entry.insert(0, default_name)
    name_entry.pack(pady=6)

    port_entry = customtkinter.CTkEntry(dialog, width=280, height=34, placeholder_text="Cổng TCP (49152 - 65535)")
    port_entry.insert(0, str(default_port))
    port_entry.pack(pady=6)

    err_lbl = customtkinter.CTkLabel(dialog, text="", text_color="#ef4444", font=customtkinter.CTkFont(size=11))
    err_lbl.pack(pady=(2, 2))

    def _submit(_event: Any = None) -> None:
        """Kiểm tra Tên và Cổng TCP (1..65535) nhập từ dialog, lưu kết quả rồi đóng hộp thoại."""
        nonlocal result
        entered_name = name_entry.get().strip() or default_name or "User"
        try:
            entered_port = int(port_entry.get().strip())
            if not (1 <= entered_port <= 65535):
                raise ValueError
        except ValueError:
            err_lbl.configure(text="Cổng TCP phải là số từ 1 đến 65535.")
            return
        result = (entered_name, entered_port)
        dialog.destroy()

    start_btn = customtkinter.CTkButton(dialog, text="Bắt đầu trò chuyện", width=280, height=36, command=_submit)
    start_btn.pack(pady=(4, 14))

    name_entry.bind("<Return>", _submit)
    port_entry.bind("<Return>", _submit)
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    name_entry.focus_set()
    dialog.mainloop()
    return result


# Cấu hình định dạng logging toàn hệ thống
def setup_logging(level: int = logging.INFO) -> None:
    """Cấu hình định dạng logging toàn hệ thống và chuyển hướng stdout/stderr khi chạy bản đóng gói (frozen)."""
    if getattr(sys, "frozen", False):
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


# Đăng ký tín hiệu ngắt để giải phóng tài nguyên an toàn khi thoát
def setup_shutdown_handlers(cleanup_callbacks: List[Callable[[], None]]) -> None:
    """Đăng ký bộ xử lý tín hiệu SIGINT/SIGTERM để chạy lần lượt cleanup_callbacks khi tắt chương trình."""
    def _handle_signal(signum: int, frame: Any) -> None:
        """Gọi toàn bộ hàm dọn dẹp tài nguyên khi nhận tín hiệu ngắt từ hệ điều hành rồi thoát tiến trình."""
        logging.getLogger("Main").info("Nhận tín hiệu ngắt (%s), đang dọn dẹp tài nguyên...", signum)
        for callback in list(cleanup_callbacks):
            try:
                callback()
            except Exception as exc:
                logging.getLogger("Main").error("Lỗi khi dọn dẹp tài nguyên: %s", exc)
        sys.exit(0)

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)


# Khởi tạo các module hạ tầng và mở giao diện GUI hoặc CLI tương ứng
def main() -> None:
    """Điểm khởi chạy chính: nạp tham số/cấu hình, dựng các module UDP/TCP/Logic (hoặc Mock) rồi chạy giao diện GUI/CLI."""
    args = parse_arguments()
    setup_logging(logging.WARNING if args.cli else logging.INFO)
    logger = logging.getLogger("Main")

    if not args.cli and not args.name_provided:
        user_cfg_path = os.path.join(_get_app_data_dir(), "user_config.json")
        saved_cfg = _load_user_config(user_cfg_path)
        if saved_cfg is not None:
            saved_name, saved_port = saved_cfg
            if args.port_provided:
                args.name = saved_name
            elif _is_tcp_port_available(saved_port):
                args.name, args.port = saved_name, saved_port
            else:
                chosen = _prompt_gui_startup_config(saved_name, _find_available_tcp_port(saved_port + 1))
                if chosen is None:
                    return
                args.name, args.port = chosen
        else:
            default_name = (socket.gethostname() or "User").strip() or "User"
            default_port = args.port if args.port_provided else _find_available_tcp_port(49152)
            chosen = _prompt_gui_startup_config(default_name, default_port)
            if chosen is None:
                return
            args.name, args.port = chosen
            _save_user_config(user_cfg_path, args.name, args.port)
    else:
        args.name = (args.name or "User").strip() or "User"
        args.port = args.port if args.port_provided else 49152

    cleanup_callbacks: List[Callable[[], None]] = []
    cleaned_up = False

    def _run_cleanup() -> None:
        """Đảm bảo gọi ngược danh sách cleanup_callbacks đúng một lần để đóng socket và dừng luồng nền an toàn."""
        nonlocal cleaned_up
        if cleaned_up:
            return
        cleaned_up = True
        for callback in reversed(cleanup_callbacks):
            try:
                callback()
            except Exception as exc:
                logger.error("Lỗi khi giải phóng tài nguyên: %s", exc)

    setup_shutdown_handlers([_run_cleanup])

    from core_common.utils import ensure_download_dir
    ensure_download_dir()

    if args.mock:
        from mock_testing.mock_controller import MockController
        mock_ctrl = MockController(my_name=args.name)
        controller = _AppController(
            my_name=args.name,
            my_port=args.port,
            tracker=mock_ctrl.peer_tracker,
            session=mock_ctrl.session_manager,
            mock_ctrl=mock_ctrl,
            cleanup_callback=_run_cleanup,
        )
        mock_ctrl.peer_tracker.on_peers_updated = controller.on_peers_changed
        mock_ctrl.session_manager.on_chat_message = controller.on_chat_message
        mock_ctrl.session_manager.on_unread_notification = controller.on_unread_notification
        mock_ctrl.session_manager.on_system_notice = controller._emit_notice
        mock_ctrl.on_file_progress = controller.on_file_progress
        mock_ctrl.start()
        cleanup_callbacks.append(mock_ctrl.stop)
    else:
        from core_common.constants import BROADCAST_INTERVAL, PEER_TIMEOUT, UDP_PORT
        from core_common.utils import get_all_local_ips
        from peer_discovery.peer_tracker import PeerTracker
        from chat_management.message_store import MessageStore
        from chat_management.session_manager import SessionManager
        from file_transfer.file_receiver import FileReceiver
        from network_framing.protocol_packer import pack_chat_message, pack_peer_handshake
        from network_framing.protocol_parser import parse_next_frame
        from network_framing.socket_reader import recv_exact
        from tcp_transport.tcp_client import connect_to_peer
        from tcp_transport.tcp_server import start_tcp_server, stop_tcp_server

        def _send_network_message(partner: Any, text: str) -> bool:
            """Kết nối TCP tới partner, gửi gói handshake PEER kèm gói tin MSG rồi đóng socket."""
            sock = connect_to_peer(partner.ip, partner.tcp_port, timeout=3.0)
            if sock is None:
                return False
            try:
                sock.sendall(pack_peer_handshake(args.name, args.port) + pack_chat_message(text))
                return True
            except OSError:
                return False
            finally:
                try:
                    sock.close()
                except OSError:
                    pass

        tracker = PeerTracker(timeout=PEER_TIMEOUT)
        message_store = MessageStore(storage_path=_get_history_storage_path(args.name))
        session = SessionManager(
            my_name=args.name,
            peer_tracker=tracker,
            message_store=message_store,
            send_network_message_func=_send_network_message,
        )
        file_receiver = FileReceiver()
        controller = _AppController(
            my_name=args.name,
            my_port=args.port,
            tracker=tracker,
            session=session,
            cleanup_callback=_run_cleanup,
        )
        tracker.on_peers_updated = controller.on_peers_changed
        tracker.on_peer_offline = controller.on_peer_offline
        session.on_chat_message = controller.on_chat_message
        session.on_unread_notification = controller.on_unread_notification
        session.on_system_notice = controller._emit_notice
        tracker.start()
        cleanup_callbacks.append(tracker.stop)

        try:
            from peer_discovery import udp_listener
            if hasattr(udp_listener, "UDPListener"):
                listener = udp_listener.UDPListener(
                    my_tcp_port=args.port,
                    local_ips=get_all_local_ips(),
                    on_peer_hello=tracker.add_or_update_peer,
                )
                listener.start()
                cleanup_callbacks.append(listener.stop)
            elif hasattr(udp_listener, "start_udp_listener"):
                udp_sock, _, udp_listen_stop = udp_listener.start_udp_listener(
                    on_peer_hello=tracker.add_or_update_peer,
                    my_tcp_port=args.port,
                    udp_port=UDP_PORT,
                )
                cleanup_callbacks.append(
                    lambda: udp_listener.stop_udp_listener(udp_sock, udp_listen_stop)
                )
        except Exception as exc:
            logger.warning("Chưa khởi chạy được UDP Listener: %s", exc)

        try:
            from peer_discovery import udp_broadcaster
            if hasattr(udp_broadcaster, "UDPBroadcaster"):
                broadcaster = udp_broadcaster.UDPBroadcaster(
                    my_name=args.name,
                    my_tcp_port=args.port,
                    get_status=controller.get_status,
                )
                broadcaster.start()
                cleanup_callbacks.append(broadcaster.stop)
            elif hasattr(udp_broadcaster, "start_udp_broadcaster"):
                _, udp_bcast_stop = udp_broadcaster.start_udp_broadcaster(
                    my_name=args.name,
                    my_tcp_port=args.port,
                    get_status_callback=controller.get_status,
                    udp_port=UDP_PORT,
                    interval=BROADCAST_INTERVAL,
                )
                cleanup_callbacks.append(
                    lambda: udp_broadcaster.stop_udp_broadcaster(udp_bcast_stop)
                )
        except Exception as exc:
            logger.warning("Chưa khởi chạy được UDP Broadcaster: %s", exc)

        def _handle_client_socket(client_sock: Any, client_ip: str, client_port: int) -> None:
            """Vòng lặp đọc từng khung dữ liệu TCP (PEER, MSG, FILE, BYE) trên kết nối đến và phân phối về tracker/session/file_receiver."""
            peer_name = client_ip
            peer_id = f"{client_ip}:{client_port}"
            try:
                while True:
                    frame = parse_next_frame(client_sock)
                    if frame is None:
                        break
                    frame_type, payload = frame
                    if frame_type == "PEER":
                        peer_name, peer_tcp_port = payload
                        peer_id = f"{client_ip}:{peer_tcp_port}"
                        tracker.add_or_update_peer(peer_name, client_ip, peer_tcp_port, "online")
                    elif frame_type == "MSG":
                        raw = recv_exact(client_sock, payload)
                        if raw is None:
                            break
                        session.on_message_received(peer_id, peer_name, raw.decode("utf-8", errors="replace"))
                    elif frame_type == "FILE":
                        filename, total_size = payload
                        if peer_name == client_ip:
                            for p in tracker.get_online_peers():
                                if p.ip == client_ip:
                                    peer_id = p.peer_id
                                    peer_name = p.name
                                    break
                        try:
                            saved = file_receiver.receive_file(
                                client_sock,
                                filename,
                                total_size,
                                progress_callback=lambda **kw: controller.on_file_progress(**kw, peer_id=peer_id),
                            )
                            from ui_gui.media_helper import detect_media_type
                            media_type = detect_media_type(saved)
                            session.on_file_received(
                                sender_peer_id=peer_id,
                                sender_name=peer_name,
                                file_path=saved,
                                file_size=total_size,
                                msg_type=media_type,
                            )
                        except Exception as exc:
                            controller._emit_notice(f"[Lỗi] Nhận file '{filename}' thất bại: {exc}")
                        break
                    elif frame_type == "BYE":
                        session.handle_peer_disconnected(peer_id)
                        break
            finally:
                try:
                    client_sock.close()
                except OSError:
                    pass

        def _on_incoming_connection(client_sock: Any, client_ip: str, client_port: int) -> None:
            """Callback được TCP Server gọi khi có kết nối mới; sinh luồng daemon chạy _handle_client_socket."""
            threading.Thread(
                target=_handle_client_socket,
                args=(client_sock, client_ip, client_port),
                daemon=True,
            ).start()

        server_sock = start_tcp_server(args.port, _on_incoming_connection)
        if server_sock is not None:
            cleanup_callbacks.append(lambda: stop_tcp_server(server_sock))

    try:
        if args.cli:
            from ui_cli.console_app import run_cli
            run_cli(args.name, args.port, controller)
        else:
            from ui_gui.main_window import MainWindow
            app = MainWindow(args.name, args.port, controller)
            controller.register_ui_callbacks(
                on_notice=app.show_system_notice,
                on_peers_updated=lambda peers: app.update_peer_list(peers, controller.get_unread_counts()),
                on_chat_obj=lambda msg: app.append_chat_message(
                    msg.sender_name,
                    msg.text,
                    msg.is_me,
                    msg_type=getattr(msg, "msg_type", "text"),
                    file_path=getattr(msg, "file_path", None),
                    file_size=getattr(msg, "file_size", 0),
                ),
                on_file_progress=app.update_file_progress,
            )

            def _on_gui_partner_changed(partner: Any, history: List[Any]) -> None:
                """Cập nhật khung lịch sử chat và làm mới badge unread trên danh sách peer khi đổi đối tác ở GUI."""
                def _apply() -> None:
                    if partner is not None:
                        app.current_partner_id = partner.peer_id
                        app.chat_view.set_partner_info(partner.name, partner.peer_id, getattr(partner, "status", "online"))
                        app.chat_view.display_history(history, animated=False)
                    else:
                        app.current_partner_id = None
                        app.chat_view.set_partner_info("", "")
                        app.chat_view.clear_chat()
                        app.progress_bar.reset_and_hide()
                    app.peer_list_view.render_peers(
                        controller.tracker.get_online_peers(),
                        controller.get_unread_counts(),
                        app.current_partner_id,
                    )

                app.after(0, _apply)

            if controller._session is not None:
                controller._session.on_partner_changed = _on_gui_partner_changed

            app.update_peer_list(controller.tracker.get_online_peers(), controller.get_unread_counts())
            app.mainloop()
    finally:
        _run_cleanup()


if __name__ == "__main__":
    main()
