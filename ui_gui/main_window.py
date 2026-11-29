"""
Module: ui_gui/main_window.py
Mục đích: Lớp cửa sổ chính (CustomTkinter) tích hợp Sidebar, Chat Area kiểu Messenger/Zalo,
hiệu ứng loang màu Gradient (Pillow) và quản lý Theme hoàn toàn khép kín nội bộ.

Thư viện cần dùng (Imports):
- `customtkinter`, `typing`, `core_common.models`, `ui_gui` components

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `MainWindow(customtkinter.CTk)`:
• `__init__(my_name: str, my_tcp_port: int, controller: Any)`
  - Khởi tạo cửa sổ CustomTkinter tích hợp Sidebar, Chat Area.
• `update_peer_list(peers: List[Peer], unread_counts: Dict[str, int]) -> None`
  - Hàm thread-safe cập nhật danh sách bạn bè từ luồng mạng: `self.after(0, ...)`.
• `append_chat_message(sender_name: str, text: str, is_me: bool) -> None`
  - Cập nhật tin nhắn mới lên khung chat thread-safe: `self.after(0, ...)`.
• `update_file_progress(direction: str, filename: str, total_size: int, pct: int, done: bool) -> None`
  - Cập nhật thanh tiến trình gửi/nhận file.
• `show_system_notice(notice: str) -> None`
  - Hiển thị thông báo hệ thống lên giao diện.
• `open_settings_dialog() -> None`
  - Mở cửa sổ popup cài đặt và chuyển đổi Theme giao diện.
• `apply_theme(theme: Dict[str, Any]) -> None`
  - Cập nhật màu sắc toàn bộ cửa sổ chính và các widget con theo Theme.
• `on_closing() -> None`
  - Xử lý khi đóng cửa sổ: dọn dẹp tài nguyên và tắt ứng dụng an toàn.
"""

import tkinter
from tkinter import filedialog, messagebox
from typing import Any, Dict, List, Optional
import customtkinter

try:
    from core_common.models import Peer
except ImportError:
    try:
        from ..core_common.models import Peer
    except ImportError:
        class Peer:  # type: ignore
            def __init__(self, name: str = "", ip: str = "", tcp_port: int = 0, status: str = "online"):
                """Khởi tạo lớp Peer dự phòng khi không import được core_common.models."""
                self.name = name
                self.ip = ip
                self.tcp_port = int(tcp_port)
                self.status = status
            @property
            def peer_id(self) -> str:
                """Trả về chuỗi định danh `ip:tcp_port` cho lớp Peer dự phòng."""
                return f"{self.ip}:{self.tcp_port}"

try:
    from ui_gui.peer_list_view import PeerListView
    from ui_gui.chat_view import ChatView
    from ui_gui.progress_bar_widget import ProgressBarWidget
    from ui_gui.icon_loader import load_icon, create_theme_dot_icon, create_empty_icon
except ImportError:
    from .peer_list_view import PeerListView
    from .chat_view import ChatView
    from .progress_bar_widget import ProgressBarWidget
    from .icon_loader import load_icon, create_theme_dot_icon, create_empty_icon

# Tách biệt hoàn toàn ThemeManager: Chỉ nạp nội bộ, nếu không có vẫn chạy bình thường
try:
    from .theme_manager import ThemeManager, create_gradient_image
except Exception:
    try:
        from ui_gui.theme_manager import ThemeManager, create_gradient_image
    except Exception:
        ThemeManager = None  # type: ignore
        create_gradient_image = None  # type: ignore


class MainWindow(customtkinter.CTk):
    """
    Cửa sổ chính của ứng dụng Chat Socket mạng LAN.
    Hỗ trợ giao diện loang màu Gradient (Pillow), khung chat kiểu Messenger/Zalo,
    và quản lý Theme độc lập khép kín bên trong ui_gui.
    """

    def __init__(self, my_name: str, my_tcp_port: int, controller: Any) -> None:
        """
        Khởi tạo cửa sổ CustomTkinter tích hợp Sidebar, Chat Area.
        """
        super().__init__()

        self.my_name = my_name
        self.my_tcp_port = int(my_tcp_port)
        self.controller = controller
        self.current_partner_id: Optional[str] = None
        self._bg_image_ref: Any = None
        self._is_active_status: bool = True
        self._drawer_anim_jobs: Dict[str, Optional[str]] = {}
        self._active_subdrawer: Optional[str] = None

        # Khởi tạo Theme Manager nội bộ (nếu có)
        self.theme_manager = ThemeManager() if ThemeManager is not None else None

        # Cấu hình cửa sổ
        self.title(f"LANMESS - [{self.my_name}] (Cổng: {self.my_tcp_port})")
        self.geometry("980x640")
        self.minsize(820, 520)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Cấu hình Grid chính
        self.grid_columnconfigure(0, weight=0, minsize=260)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

        # Đăng ký listener và áp dụng theme ban đầu
        if self.theme_manager is not None:
            self.theme_manager.register_listener(self.apply_theme)
            self.apply_theme(self.theme_manager.get_theme())

    def _build_sidebar(self) -> None:
        """Khởi tạo cột Sidebar bên trái."""
        self.sidebar_frame = customtkinter.CTkFrame(self, width=260, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar_frame.grid_rowconfigure(2, weight=1)
        self.sidebar_frame.grid_columnconfigure(0, weight=1)

        # 1. Hàng tiêu đề ứng dụng: LANMESS bên trái + Icon Cài đặt góc phải
        self.top_bar_frame = customtkinter.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.top_bar_frame.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")
        self.top_bar_frame.grid_columnconfigure(0, weight=1)

        self.app_title_label = customtkinter.CTkLabel(
            self.top_bar_frame,
            text="LANMESS",
            font=customtkinter.CTkFont(size=20, weight="bold"),
            anchor="w"
        )
        self.app_title_label.grid(row=0, column=0, sticky="w")

        self._user_icon = load_icon("user.png", (16, 16))
        self._port_icon = load_icon("port.png", (16, 16))
        self._green_dot_icon = load_icon("green_dot.png", (12, 12))
        self._yellow_dot_icon = load_icon("yellow_dot.png", (12, 12))
        self._setting_icon = load_icon("setting.png", (18, 18))
        self._back_icon = load_icon("back.png", (18, 18))
        self._chat_icon = load_icon("chat.png", (18, 18))
        self._theme_icon = load_icon("theme.png", (18, 18))
        self._theme_dot_icon = create_theme_dot_icon(10)
        self._theme_empty_icon = create_empty_icon(10)

        self.settings_btn = customtkinter.CTkButton(
            self.top_bar_frame,
            text="" if self._setting_icon else "⚙",
            image=self._setting_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            command=self.toggle_settings_panel
        )
        self.settings_btn.grid(row=0, column=1, sticky="e")

        # 2. Thẻ thông tin cá nhân
        self.user_card = customtkinter.CTkFrame(self.sidebar_frame, corner_radius=8)
        self.user_card.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")

        self.user_name_label = customtkinter.CTkLabel(
            self.user_card,
            text=f" Tên: {self.my_name}",
            image=self._user_icon,
            compound="left",
            font=customtkinter.CTkFont(size=12),
            fg_color="transparent",
            anchor="w"
        )
        self.user_name_label.pack(fill="x", padx=10, pady=(8, 2))

        self.user_port_label = customtkinter.CTkLabel(
            self.user_card,
            text=f" Port: {self.my_tcp_port}",
            image=self._port_icon,
            compound="left",
            font=customtkinter.CTkFont(size=12),
            fg_color="transparent",
            anchor="w"
        )
        self.user_port_label.pack(fill="x", padx=10, pady=2)

        self.user_status_label = customtkinter.CTkLabel(
            self.user_card,
            text="  Trạng thái: Trực tuyến",
            image=self._green_dot_icon,
            compound="left",
            font=customtkinter.CTkFont(size=12),
            fg_color="transparent",
            anchor="w"
        )
        self.user_status_label.pack(fill="x", padx=12, pady=(2, 8))

        # 3. Khung danh sách bạn bè trực tuyến (tiêu đề tô đậm + đường kẻ siêu mảnh)
        self.peers_section = customtkinter.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.peers_section.grid(row=2, column=0, sticky="nsew", padx=12, pady=(4, 12))
        self.peers_section.grid_rowconfigure(2, weight=1)
        self.peers_section.grid_columnconfigure(0, weight=1)

        self.peers_header_label = customtkinter.CTkLabel(
            self.peers_section,
            text="Bạn bè trực tuyến",
            font=customtkinter.CTkFont(size=13, weight="bold"),
            fg_color="transparent",
            anchor="w"
        )
        self.peers_header_label.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 4))

        self.peers_divider = tkinter.Frame(
            self.peers_section,
            height=1,
            bd=0,
            highlightthickness=0,
            bg="#f1f5f9"
        )
        self.peers_divider.grid(row=1, column=0, sticky="ew", pady=(0, 4))

        self.peer_list_view = PeerListView(
            self.peers_section,
            on_peer_selected=self._handle_peer_selected,
            corner_radius=0
        )
        self.peer_list_view.grid(row=2, column=0, sticky="nsew")

        # 4. Bảng cài đặt trượt xuống (mặc định ẩn)
        self._build_settings_panel()

    def _build_settings_panel(self) -> None:
        """Tạo các cửa sổ cài đặt trượt từ bên trái sang đến mép khung chat."""
        # --- 1. Cửa sổ Cài đặt chính ---
        self.settings_drawer = customtkinter.CTkFrame(
            self.sidebar_frame,
            corner_radius=0,
            width=260
        )

        self.settings_right_line = tkinter.Frame(
            self.settings_drawer, width=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.settings_right_line.pack(side="right", fill="y")

        settings_header = customtkinter.CTkFrame(self.settings_drawer, fg_color="transparent")
        settings_header.pack(fill="x", padx=10, pady=(14, 8))

        self.settings_back_btn = customtkinter.CTkButton(
            settings_header,
            text="" if self._back_icon else "←",
            image=self._back_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            command=self._close_settings_drawer
        )
        self.settings_back_btn.pack(side="left", padx=(0, 6))

        self.settings_title_label = customtkinter.CTkLabel(
            settings_header,
            text="Cài đặt",
            font=customtkinter.CTkFont(size=17, weight="bold"),
            fg_color="transparent",
            anchor="w"
        )
        self.settings_title_label.pack(side="left")

        self.settings_header_divider = tkinter.Frame(
            self.settings_drawer, height=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.settings_header_divider.pack(fill="x", padx=12, pady=(0, 10))

        # 2 mục: Trạng thái hoạt động (icon chat) & Chủ đề (icon theme), không nền vuông
        self.menu_status_btn = customtkinter.CTkButton(
            self.settings_drawer,
            text="  Trạng thái hoạt động",
            image=self._chat_icon,
            compound="left",
            anchor="w",
            height=40,
            corner_radius=8,
            fg_color="transparent",
            font=customtkinter.CTkFont(size=13),
            command=lambda: self._open_subdrawer("status")
        )
        self.menu_status_btn.pack(fill="x", padx=12, pady=4)

        self.menu_theme_btn = customtkinter.CTkButton(
            self.settings_drawer,
            text="  Chủ đề",
            image=self._theme_icon,
            compound="left",
            anchor="w",
            height=40,
            corner_radius=8,
            fg_color="transparent",
            font=customtkinter.CTkFont(size=13),
            command=lambda: self._open_subdrawer("theme")
        )
        self.menu_theme_btn.pack(fill="x", padx=12, pady=4)

        # --- 2. Cửa sổ con: Trạng thái hoạt động ---
        self.status_subdrawer = customtkinter.CTkFrame(
            self.sidebar_frame,
            corner_radius=0,
            width=260
        )

        self.status_right_line = tkinter.Frame(
            self.status_subdrawer, width=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.status_right_line.pack(side="right", fill="y")

        status_header = customtkinter.CTkFrame(self.status_subdrawer, fg_color="transparent")
        status_header.pack(fill="x", padx=10, pady=(14, 8))

        self.status_back_btn = customtkinter.CTkButton(
            status_header,
            text="" if self._back_icon else "←",
            image=self._back_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            command=lambda: self._close_subdrawer("status")
        )
        self.status_back_btn.pack(side="left", padx=(0, 6))

        self.status_title_label = customtkinter.CTkLabel(
            status_header,
            text="Trạng thái hoạt động",
            font=customtkinter.CTkFont(size=15, weight="bold"),
            fg_color="transparent",
            anchor="w"
        )
        self.status_title_label.pack(side="left")

        self.status_header_divider = tkinter.Frame(
            self.status_subdrawer, height=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.status_header_divider.pack(fill="x", padx=12, pady=(0, 14))

        self.active_status_var = customtkinter.BooleanVar(value=True)
        self.settings_status_switch = customtkinter.CTkSwitch(
            self.status_subdrawer,
            text="Đang bật (Trực tuyến)",
            variable=self.active_status_var,
            font=customtkinter.CTkFont(size=13),
            command=self._on_toggle_active_status
        )
        self.settings_status_switch.pack(fill="x", padx=18, pady=6)

        # --- 3. Cửa sổ con: Chủ đề (2 dòng Đen / Trắng) ---
        self.theme_subdrawer = customtkinter.CTkFrame(
            self.sidebar_frame,
            corner_radius=0,
            width=260
        )

        self.theme_right_line = tkinter.Frame(
            self.theme_subdrawer, width=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.theme_right_line.pack(side="right", fill="y")

        theme_header = customtkinter.CTkFrame(self.theme_subdrawer, fg_color="transparent")
        theme_header.pack(fill="x", padx=10, pady=(14, 8))

        self.theme_back_btn = customtkinter.CTkButton(
            theme_header,
            text="" if self._back_icon else "←",
            image=self._back_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            command=lambda: self._close_subdrawer("theme")
        )
        self.theme_back_btn.pack(side="left", padx=(0, 6))

        self.theme_title_label = customtkinter.CTkLabel(
            theme_header,
            text="Chủ đề",
            font=customtkinter.CTkFont(size=16, weight="bold"),
            fg_color="transparent",
            anchor="w"
        )
        self.theme_title_label.pack(side="left")

        self.theme_header_divider = tkinter.Frame(
            self.theme_subdrawer, height=1, bd=0, highlightthickness=0, bg="#f1f5f9"
        )
        self.theme_header_divider.pack(fill="x", padx=12, pady=(0, 10))

        self.theme_row_buttons: Dict[str, customtkinter.CTkButton] = {}
        for t_name in ("Trắng", "Đen"):
            btn = customtkinter.CTkButton(
                self.theme_subdrawer,
                text=f"  {t_name}",
                image=self._theme_empty_icon,
                compound="left",
                anchor="w",
                height=38,
                corner_radius=8,
                fg_color="transparent",
                font=customtkinter.CTkFont(size=13),
                command=lambda name=t_name: self._on_select_theme(name)
            )
            btn.pack(fill="x", padx=14, pady=3)
            self.theme_row_buttons[t_name] = btn

    def _build_main_area(self) -> None:
        """Khởi tạo vùng chính bên phải chứa ChatView và ProgressBar."""
        self.right_frame = customtkinter.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(1, weight=0)

        # Khung chat phong cách Messenger / Zalo
        self.chat_view = ChatView(
            self.right_frame,
            on_send_message=self._handle_send_message,
            on_send_file=self._handle_send_file,
            on_leave_chat=self._handle_leave_chat,
            corner_radius=0
        )
        self.chat_view.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # Thanh tiến trình truyền file (ẩn mặc định khi mới mở app)
        self.progress_bar = ProgressBarWidget(self.right_frame)
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))
        self.progress_bar.grid_remove()

    def _handle_peer_selected(self, peer_id: str) -> None:
        """Xử lý khi người dùng click chọn đối tác trò chuyện từ danh sách."""
        if self.current_partner_id == peer_id:
            return

        self.current_partner_id = peer_id

        partner_name = getattr(self, "_peer_names", {}).get(peer_id, peer_id)
        partner_status = getattr(self, "_peer_statuses", {}).get(peer_id, "online")
        if self.controller and hasattr(self.controller, "start_chat_with"):
            res = self.controller.start_chat_with(peer_id)
            if res and hasattr(res, "name"):
                partner_name = res.name
            if res and hasattr(res, "status"):
                partner_status = res.status

        self.chat_view.set_partner_info(partner_name, peer_id, partner_status)
        self.progress_bar.reset_and_hide()
        self.show_system_notice(f"Đã bắt đầu phiên trò chuyện với {partner_name}.")

    def _execute_slash_command(self, text: str) -> None:
        """Thực thi các câu lệnh '/' ngay trên giao diện GUI."""
        try:
            from command_handler.command_router import parse_command_line
            cmd_name, args_list = parse_command_line(text)
        except Exception:
            parts = text.strip().split()
            cmd_name = parts[0].lower() if parts else ""
            args_list = parts[1:]

        if cmd_name == "/help":
            if self.controller and hasattr(self.controller, "handle_help"):
                self.controller.handle_help()
            else:
                self.show_system_notice(
                    "Các lệnh hỗ trợ:\n"
                    "  /list                 : Danh sách bạn bè online\n"
                    "  /chat <tên|STT>       : Bắt đầu chat với bạn bè\n"
                    "  /send <đường_dẫn>     : Gửi file cho đối tác hiện tại\n"
                    "  /leave                : Rời phiên chat hiện tại\n"
                    "  /status <online|away> : Đổi trạng thái hiển thị\n"
                    "  /help                 : Xem hướng dẫn lệnh\n"
                    "  /quit                 : Thoát chương trình"
                )
        elif cmd_name == "/list":
            if self.controller and hasattr(self.controller, "handle_list"):
                self.controller.handle_list()
            else:
                peer_names = getattr(self, "_peer_names", {})
                if not peer_names:
                    self.show_system_notice("Hiện không có bạn bè nào đang online.")
                else:
                    lines = ["=== DANH SÁCH BẠN BÈ ONLINE ==="]
                    for idx, (pid, pname) in enumerate(peer_names.items(), start=1):
                        lines.append(f"  {idx}. {pname} ({pid})")
                    self.show_system_notice("\n".join(lines))
        elif cmd_name == "/chat":
            target = " ".join(args_list).strip()
            if not target:
                self.show_system_notice("[Lỗi] Thiếu tham số. Cú pháp: /chat <tên|STT|ip:port>")
                return
            peer = None
            if self.controller and hasattr(self.controller, "start_chat_with"):
                peer = self.controller.start_chat_with(target)
            if peer is not None and hasattr(peer, "peer_id"):
                self.current_partner_id = peer.peer_id
                self.chat_view.set_partner_info(peer.name, peer.peer_id, getattr(peer, "status", "online"))
                self.peer_list_view.highlight_peer(peer.peer_id)
                self.show_system_notice(f"Đã bắt đầu phiên trò chuyện với {peer.name}.")
            elif not self.controller:
                self.show_system_notice(f"[Lỗi] Không tìm thấy bạn bè '{target}'.")
        elif cmd_name == "/send":
            filepath = " ".join(args_list).strip().strip('"').strip("'")
            if not filepath:
                self.chat_view._handle_send_file()
            else:
                self._handle_send_file(filepath)
        elif cmd_name == "/leave":
            self._handle_leave_chat()
        elif cmd_name == "/status":
            new_status = args_list[0].strip().lower() if args_list else ""
            if new_status not in ("online", "away"):
                self.show_system_notice("[Lỗi] Cú pháp: /status <online|away>")
                return
            self.active_status_var.set(new_status == "online")
            self._on_toggle_active_status()
            self.show_system_notice(f"Đã chuyển trạng thái sang: {new_status}")
        elif cmd_name == "/quit":
            self.show_system_notice("Đang ngắt kết nối và thoát...")
            self.after(100, self.on_closing)
        else:
            self.show_system_notice(f"Lệnh không hợp lệ: {cmd_name}. Gõ /help để xem hướng dẫn.")

    def _handle_send_message(self, text: str) -> None:
        """Xử lý gửi tin nhắn văn bản hoặc câu lệnh '/' khi bấm Gửi hoặc gõ Enter."""
        if text.strip().startswith("/"):
            self._execute_slash_command(text)
            return

        if not self.current_partner_id:
            self.show_system_notice("Vui lòng chọn một người bạn từ danh sách trước khi gửi tin nhắn!")
            return

        self.append_chat_message(self.my_name, text, is_me=True)

        if self.controller and hasattr(self.controller, "send_chat_message"):
            self.controller.send_chat_message(text)

    def _handle_send_file(self, file_path: str) -> None:
        """Xử lý khi người dùng chọn gửi file."""
        if not self.current_partner_id:
            self.show_system_notice("Vui lòng chọn một người bạn từ danh sách trước khi gửi file!")
            return

        if self.controller:
            if hasattr(self.controller, "send_file"):
                self.controller.send_file(file_path)
            elif hasattr(self.controller, "simulate_file_transfer"):
                self.controller.simulate_file_transfer(file_path)

    def _handle_leave_chat(self) -> None:
        """Rời khỏi phiên chat hiện tại và quay về sảnh chờ."""
        if self.controller and hasattr(self.controller, "leave_current_chat"):
            self.controller.leave_current_chat()

        self.current_partner_id = None
        self.chat_view.set_partner_info("", "")
        self.chat_view.clear_chat()
        self.show_system_notice("Bạn đang ở sảnh chờ. Chọn một bạn bè để bắt đầu trò chuyện.")

    def _animate_drawer(self, key: str, frame: customtkinter.CTkFrame, show: bool) -> None:
        """Trượt khung cài đặt từ mép trái sang chạm sát mép viền khung chat (hoặc thu lại)."""
        existing_job = self._drawer_anim_jobs.get(key)
        if existing_job is not None:
            self.after_cancel(existing_job)
            self._drawer_anim_jobs[key] = None

        if show:
            cur_relx = -1.0
            target_relx = 0.0
            frame.place(relx=cur_relx, y=0, relwidth=1.0, relheight=1.0)
            frame.lift()
        else:
            cur_relx = 0.0
            target_relx = -1.0

        state = {"relx": cur_relx}

        def _step() -> None:
            """Tính từng bước vị trí `relx` mỗi 10ms để tạo hiệu ứng trượt mượt cho ngăn kéo cài đặt."""
            diff = target_relx - state["relx"]
            if abs(diff) <= 0.12:
                if show:
                    frame.place(relx=0.0, y=0, relwidth=1.0, relheight=1.0)
                else:
                    frame.place_forget()
                self._drawer_anim_jobs[key] = None
                return

            state["relx"] += 0.12 if diff > 0 else -0.12
            frame.place(relx=state["relx"], y=0, relwidth=1.0, relheight=1.0)
            self._drawer_anim_jobs[key] = self.after(10, _step)

        _step()

    def toggle_settings_panel(self) -> None:
        """Mở cửa sổ Cài đặt trượt từ bên trái sang đến mép khung chat."""
        if self.settings_drawer.winfo_ismapped():
            self._close_settings_drawer()
        else:
            self._animate_drawer("main", self.settings_drawer, show=True)

    def _close_settings_drawer(self) -> None:
        """Đóng cửa sổ Cài đặt (và mọi cửa sổ con nếu đang mở)."""
        if self.status_subdrawer.winfo_ismapped():
            self.status_subdrawer.place_forget()
        if self.theme_subdrawer.winfo_ismapped():
            self.theme_subdrawer.place_forget()
        self._active_subdrawer = None
        self._animate_drawer("main", self.settings_drawer, show=False)

    def _open_subdrawer(self, name: str) -> None:
        """Trượt cửa sổ con ('status' hoặc 'theme') đè lên cửa sổ Cài đặt cũ."""
        self._active_subdrawer = name
        target = self.status_subdrawer if name == "status" else self.theme_subdrawer
        self._animate_drawer(name, target, show=True)

    def _close_subdrawer(self, name: str) -> None:
        """Trượt đóng cửa sổ con khi bấm nút Back để quay lại cửa sổ Cài đặt."""
        target = self.status_subdrawer if name == "status" else self.theme_subdrawer
        if self._active_subdrawer == name:
            self._active_subdrawer = None
        self._animate_drawer(name, target, show=False)

    def _on_toggle_active_status(self) -> None:
        """Bật/tắt trạng thái hoạt động cá nhân."""
        self._is_active_status = bool(self.active_status_var.get())
        if self._is_active_status:
            self.user_status_label.configure(
                text="  Trạng thái: Trực tuyến",
                image=self._green_dot_icon
            )
            self.settings_status_switch.configure(text="Đang bật (Trực tuyến)")
        else:
            self.user_status_label.configure(
                text="  Trạng thái: Tắt hoạt động",
                image=self._yellow_dot_icon
            )
            self.settings_status_switch.configure(text="Đang tắt")

        if self.controller and hasattr(self.controller, "set_status"):
            self.controller.set_status("online" if self._is_active_status else "away")

    def _on_select_theme(self, theme_name: str) -> None:
        """Đổi chủ đề Trắng/Đen ngay lập tức."""
        if self.theme_manager is not None:
            self.theme_manager.set_theme(theme_name)

    def open_settings_dialog(self) -> None:
        """Giữ tương thích ngược: mở cửa sổ cài đặt trượt."""
        self.toggle_settings_panel()

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật màu sắc toàn bộ cửa sổ chính và các widget con theo Theme.
        """
        try:
            customtkinter.set_appearance_mode(theme.get("appearance_mode", "light"))
        except Exception:
            pass

        window_bg = theme.get("window_bg", "#141e30")
        sidebar_bg = theme.get("sidebar_bg", "#1b263b")
        card_bg = theme.get("card_bg", "#233148")
        text_main = theme.get("text_main", "#ffffff")
        sec_btn = theme.get("secondary_btn", "#2d3c54")
        sec_hover = theme.get("secondary_btn_hover", "#3d506e")

        self.configure(fg_color=window_bg)
        self.sidebar_frame.configure(fg_color=sidebar_bg)
        self.user_card.configure(fg_color=card_bg)
        self.user_name_label.configure(text_color=text_main)
        self.user_port_label.configure(text_color=text_main)
        self.user_status_label.configure(text_color=text_main)
        self.app_title_label.configure(text_color=text_main)

        textbox_bg = theme.get("textbox_bg", "#f1f5f9")
        current_theme_name = theme.get("name", "Trắng")

        self.settings_btn.configure(hover_color=sec_btn, text_color=text_main)

        for drawer in (self.settings_drawer, self.status_subdrawer, self.theme_subdrawer):
            drawer.configure(fg_color=sidebar_bg)
        for line in (
            self.settings_right_line,
            self.settings_header_divider,
            self.status_right_line,
            self.status_header_divider,
            self.theme_right_line,
            self.theme_header_divider,
        ):
            line.configure(bg=textbox_bg)

        for btn in (
            self.settings_back_btn,
            self.status_back_btn,
            self.theme_back_btn,
            self.menu_status_btn,
            self.menu_theme_btn,
        ):
            btn.configure(hover_color=sec_btn, text_color=text_main)

        for lbl in (
            self.settings_title_label,
            self.status_title_label,
            self.theme_title_label,
        ):
            lbl.configure(text_color=text_main)

        self.settings_status_switch.configure(text_color=text_main)

        for t_name, row_btn in self.theme_row_buttons.items():
            is_selected = (t_name == current_theme_name)
            row_btn.configure(
                text=f"  {t_name}",
                image=self._theme_dot_icon if is_selected else self._theme_empty_icon,
                compound="left",
                text_color=text_main,
                hover_color=sec_btn,
                font=customtkinter.CTkFont(size=13, weight="bold" if is_selected else "normal")
            )

        self.peers_header_label.configure(text_color=text_main)
        self.peers_divider.configure(bg=theme.get("textbox_bg", "#f1f5f9"))
        self.peer_list_view.apply_theme(theme)
        self.chat_view.apply_theme(theme)
        self.progress_bar.apply_theme(theme)

    def update_peer_list(self, peers: List[Peer], unread_counts: Dict[str, int]) -> None:
        """Hàm thread-safe cập nhật danh sách bạn bè: `self.after(0, ...)`."""
        self._peer_names = {f"{p.ip}:{p.tcp_port}": p.name for p in peers}
        self._peer_statuses = {f"{p.ip}:{p.tcp_port}": (p.status or "online") for p in peers}
        self.after(0, lambda: self.peer_list_view.render_peers(peers, unread_counts, self.current_partner_id))

    def append_chat_message(
        self,
        sender_name: str,
        text: str,
        is_me: bool,
        msg_type: str = "text",
        file_path: Optional[str] = None,
        file_size: int = 0,
    ) -> None:
        """Cập nhật tin nhắn mới lên khung chat thread-safe: `self.after(0, ...)`."""
        self.after(
            0,
            lambda: self.chat_view.add_message(
                sender_name,
                text,
                is_me,
                msg_type=msg_type,
                file_path=file_path,
                file_size=file_size,
            ),
        )

    def update_file_progress(
        self,
        direction: str,
        filename: str,
        total_size: int,
        pct: int,
        done: bool,
        peer_id: Optional[str] = None,
    ) -> None:
        """Cập nhật thanh tiến trình gửi/nhận file thread-safe (chỉ hiện ở đúng cuộc trò chuyện liên quan)."""
        def _apply() -> None:
            """Cập nhật giao diện thanh tiến trình trên luồng UI chính nếu đúng đối tác đang mở chat."""
            if peer_id is not None and peer_id != self.current_partner_id:
                return
            self.progress_bar.update_progress(direction, filename, total_size, pct, done)

        self.after(0, _apply)

    def show_system_notice(self, notice: str) -> None:
        """Hiển thị thông báo hệ thống lên giao diện."""
        self.after(0, lambda: self.chat_view.add_message("HỆ THỐNG", notice, is_me=False))

    def on_closing(self) -> None:
        """Xử lý khi đóng cửa sổ: dọn dẹp tài nguyên và tắt ứng dụng an toàn."""
        if self.controller:
            if hasattr(self.controller, "shutdown"):
                self.controller.shutdown()
            elif hasattr(self.controller, "stop"):
                self.controller.stop()

        self.destroy()


if __name__ == "__main__":
    mock_peers = [
        Peer(name="Alice", ip="192.168.1.10", tcp_port=5001, status="online"),
        Peer(name="Bob", ip="192.168.1.11", tcp_port=5002, status="online"),
    ]
    app = MainWindow(my_name="TestUser", my_tcp_port=5000, controller=None)
    app.update_peer_list(mock_peers, {"Alice": 2})
    app.append_chat_message("Alice", "Xin chào! Đây là tin nhắn mẫu.", is_me=False)
    app.append_chat_message("Alice", "Tin nhắn thứ 2 liên tiếp từ Alice.", is_me=False)
    app.append_chat_message("TestUser", "Chào Alice, giao diện chạy ổn rồi!", is_me=True)
    app.update_file_progress("send", "demo.txt", 1024 * 500, 65, False)
    app.mainloop()

