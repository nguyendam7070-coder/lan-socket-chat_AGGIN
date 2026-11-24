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
                self.name = name
                self.ip = ip
                self.tcp_port = int(tcp_port)
                self.status = status
            @property
            def peer_id(self) -> str:
                return f"{self.ip}:{self.tcp_port}"

try:
    from ui_gui.peer_list_view import PeerListView
    from ui_gui.chat_view import ChatView
    from ui_gui.progress_bar_widget import ProgressBarWidget
except ImportError:
    from .peer_list_view import PeerListView
    from .chat_view import ChatView
    from .progress_bar_widget import ProgressBarWidget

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

        # Khởi tạo Theme Manager nội bộ (nếu có)
        self.theme_manager = ThemeManager() if ThemeManager is not None else None

        # Cấu hình cửa sổ
        self.title(f"LAN Socket Chat - [{self.my_name}] (Cổng: {self.my_tcp_port})")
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

        # 1. Logo & Tiêu đề ứng dụng
        self.app_title_label = customtkinter.CTkLabel(
            self.sidebar_frame,
            text="📡 LAN CHAT APP",
            font=customtkinter.CTkFont(size=18, weight="bold")
        )
        self.app_title_label.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="w")

        # 2. Thẻ thông tin cá nhân
        self.user_card = customtkinter.CTkFrame(self.sidebar_frame, corner_radius=8)
        self.user_card.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")

        user_info_text = f"👤 Tên: {self.my_name}\n🔌 Port: {self.my_tcp_port}\n🟢 Trạng thái: Trực tuyến"
        self.user_info_label = customtkinter.CTkLabel(
            self.user_card,
            text=user_info_text,
            font=customtkinter.CTkFont(size=12),
            justify="left",
            anchor="w"
        )
        self.user_info_label.pack(fill="x", padx=10, pady=8)

        # 3. Khung cuộn danh sách bạn bè trực tuyến
        self.peer_list_view = PeerListView(
            self.sidebar_frame,
            on_peer_selected=self._handle_peer_selected,
            corner_radius=8,
            label_text="👥 Bạn bè trực tuyến"
        )
        self.peer_list_view.grid(row=2, column=0, sticky="nsew", padx=12, pady=4)

        # 4. Cụm nút điều khiển dưới chân Sidebar (Rời chat & Cài đặt)
        self.bottom_btn_frame = customtkinter.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.bottom_btn_frame.grid(row=3, column=0, padx=12, pady=(8, 16), sticky="ew")
        self.bottom_btn_frame.grid_columnconfigure(0, weight=1)
        self.bottom_btn_frame.grid_columnconfigure(1, weight=1)

        self.leave_btn = customtkinter.CTkButton(
            self.bottom_btn_frame,
            text="🚪 Rời chat",
            command=self._handle_leave_chat
        )
        self.leave_btn.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        self.settings_btn = customtkinter.CTkButton(
            self.bottom_btn_frame,
            text="⚙️ Cài đặt",
            command=self.open_settings_dialog
        )
        self.settings_btn.grid(row=0, column=1, padx=(4, 0), sticky="ew")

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
            corner_radius=0
        )
        self.chat_view.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

        # Thanh tiến trình truyền file
        self.progress_bar = ProgressBarWidget(self.right_frame)
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))

    def _handle_peer_selected(self, peer_id: str) -> None:
        """Xử lý khi người dùng click chọn đối tác trò chuyện từ danh sách."""
        self.current_partner_id = peer_id

        partner_name = peer_id
        if self.controller and hasattr(self.controller, "start_chat_with"):
            res = self.controller.start_chat_with(peer_id)
            if res and hasattr(res, "name"):
                partner_name = res.name

        self.chat_view.set_partner_info(partner_name, peer_id)
        self.show_system_notice(f"Đã bắt đầu phiên trò chuyện với {partner_name} ({peer_id}).")

    def _handle_send_message(self, text: str) -> None:
        """Xử lý gửi tin nhắn văn bản khi bấm Gửi hoặc gõ Enter."""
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

        self.show_system_notice(f"Đang chuẩn bị gửi file: {file_path}")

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

    def open_settings_dialog(self) -> None:
        """
        Mở cửa sổ popup Modal Cài đặt Theme giao diện (hoàn toàn khép kín nội bộ).
        """
        if self.theme_manager is None:
            messagebox.showinfo("Cài đặt", "Theme Manager hiện không khả dụng.")
            return

        dialog = customtkinter.CTkToplevel(self)
        dialog.title("⚙️ Cài đặt Theme Giao diện")
        dialog.geometry("420x460")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        title_lbl = customtkinter.CTkLabel(
            dialog,
            text="TÙY CHỌN THEME LOANG MÀU (GRADIENT)",
            font=customtkinter.CTkFont(size=14, weight="bold")
        )
        title_lbl.pack(pady=(16, 8))

        theme_frame = customtkinter.CTkFrame(dialog, corner_radius=8)
        theme_frame.pack(fill="x", padx=16, pady=8)

        lbl_choose = customtkinter.CTkLabel(theme_frame, text="Chọn Theme:", font=customtkinter.CTkFont(size=12))
        lbl_choose.pack(anchor="w", padx=12, pady=(10, 4))

        theme_names = self.theme_manager.get_available_theme_names()
        selected_var = customtkinter.StringVar(value=self.theme_manager.current_theme_name)

        preview_box = customtkinter.CTkFrame(dialog, corner_radius=8)
        preview_box.pack(fill="x", padx=16, pady=8)

        preview_lbl = customtkinter.CTkLabel(
            preview_box,
            text="Bản xem trước màu sắc và bong bóng chat:",
            font=customtkinter.CTkFont(size=12, weight="bold")
        )
        preview_lbl.pack(anchor="w", padx=10, pady=(8, 4))

        swatches_frame = customtkinter.CTkFrame(preview_box, fg_color="transparent")
        swatches_frame.pack(fill="x", padx=10, pady=4)

        swatch_labels: Dict[str, customtkinter.CTkLabel] = {}
        items = [
            ("Nền loang", "gradient_start"),
            ("Nút chính", "primary_btn"),
            ("Bong bóng Bạn", "me_bubble_bg"),
            ("Bong bóng Bạn bè", "partner_bubble_bg")
        ]
        for name, key in items:
            lbl = customtkinter.CTkLabel(swatches_frame, text=f"■ {name}", font=customtkinter.CTkFont(size=11, weight="bold"))
            lbl.pack(side="left", expand=True)
            swatch_labels[key] = lbl

        def _update_preview(th_name: str) -> None:
            if not self.theme_manager:
                return
            th = self.theme_manager.get_theme(th_name)
            for k, lbl in swatch_labels.items():
                color = th.get(k, "#ffffff")
                lbl.configure(text_color=color)

        def _on_theme_changed(choice: str) -> None:
            if self.theme_manager:
                self.theme_manager.set_theme(choice)
                _update_preview(choice)

        theme_option = customtkinter.CTkOptionMenu(
            theme_frame,
            values=theme_names,
            variable=selected_var,
            command=_on_theme_changed
        )
        theme_option.pack(fill="x", padx=12, pady=(0, 12))

        _update_preview(self.theme_manager.current_theme_name)

        def _import_theme() -> None:
            path = filedialog.askopenfilename(
                title="Chọn file cấu hình Theme JSON",
                filetypes=[("JSON Files", "*.json")]
            )
            if not path or not self.theme_manager:
                return
            new_name = self.theme_manager.import_theme_from_file(path)
            if new_name:
                updated_names = self.theme_manager.get_available_theme_names()
                theme_option.configure(values=updated_names)
                selected_var.set(new_name)
                self.theme_manager.set_theme(new_name)
                _update_preview(new_name)
                messagebox.showinfo("Thành công", f"Đã nạp và kích hoạt Theme '{new_name}'!")
            else:
                messagebox.showerror("Lỗi", "Không thể nạp file Theme JSON. Vui lòng kiểm tra định dạng!")

        btn_import = customtkinter.CTkButton(
            dialog,
            text="📁 Nhập file Theme JSON tùy biến...",
            command=_import_theme
        )
        btn_import.pack(fill="x", padx=16, pady=8)

        btn_close = customtkinter.CTkButton(
            dialog,
            text="Đóng",
            command=dialog.destroy
        )
        btn_close.pack(pady=(12, 16))

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật màu sắc toàn bộ cửa sổ chính và các widget con theo Theme.
        """
        window_bg = theme.get("window_bg", "#141e30")
        sidebar_bg = theme.get("sidebar_bg", "#1b263b")
        card_bg = theme.get("card_bg", "#233148")
        text_main = theme.get("text_main", "#ffffff")
        sec_btn = theme.get("secondary_btn", "#2d3c54")
        sec_hover = theme.get("secondary_btn_hover", "#3d506e")

        self.configure(fg_color=window_bg)
        self.sidebar_frame.configure(fg_color=sidebar_bg)
        self.user_card.configure(fg_color=card_bg)
        self.user_info_label.configure(text_color=text_main)
        self.app_title_label.configure(text_color=text_main)

        self.leave_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.settings_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)

        self.peer_list_view.apply_theme(theme)
        self.chat_view.apply_theme(theme)
        self.progress_bar.apply_theme(theme)

    def update_peer_list(self, peers: List[Peer], unread_counts: Dict[str, int]) -> None:
        """Hàm thread-safe cập nhật danh sách bạn bè: `self.after(0, ...)`."""
        self.after(0, lambda: self.peer_list_view.render_peers(peers, unread_counts, self.current_partner_id))

    def append_chat_message(self, sender_name: str, text: str, is_me: bool) -> None:
        """Cập nhật tin nhắn mới lên khung chat thread-safe: `self.after(0, ...)`."""
        self.after(0, lambda: self.chat_view.add_message(sender_name, text, is_me))

    def update_file_progress(
        self,
        direction: str,
        filename: str,
        total_size: int,
        pct: int,
        done: bool
    ) -> None:
        """Cập nhật thanh tiến trình gửi/nhận file thread-safe."""
        self.after(0, lambda: self.progress_bar.update_progress(direction, filename, total_size, pct, done))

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
