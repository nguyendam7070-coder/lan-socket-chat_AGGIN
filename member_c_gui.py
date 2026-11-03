# ==============================================================================
# FILE CỦA THÀNH VIÊN C: member_c_gui.py
# VAI TRÒ: Giao diện Người dùng (CustomTkinter GUI + Console CLI + Bộ xử lý lệnh /)
# ==============================================================================
# 1. MỤC TIÊU & MỤC ĐÍCH CỦA THÀNH VIÊN C:
#    - Mang lại giao diện trực quan, mượt mà cho người dùng trên cả 2 chế độ:
#      Cửa sổ đồ họa hiện đại CustomTkinter (Dark Mode) VÀ màn hình đen Console (`--cli`).
#    - Giải quyết triệt để bài toán Mục 4.3 của thầy: "Khi đang gõ phím mà có tin nhắn
#      bay tới thì chữ đang gõ không bao giờ bị vỡ dòng hay bị mất" (15% tổng điểm).
#
# 2. TRÁCH NHIỆM CỤ THỂ TRONG DỰ ÁN:
#    - Xây dựng bộ phân tích 7 câu lệnh chuẩn Mục 4.1: `/list`, `/chat <name|number>`,
#      `/send <file>`, `/leave`, `/status <online|away>`, `/help`, `/quit`.
#    - Thiết kế giao diện `LanChatGUI`: cột danh sách Online bên trái (kèm chấm trạng thái
#      và chuông báo tin chưa đọc `unread`), khung lịch sử chat, thanh tiến trình
#      gửi/nhận file `CTkProgressBar` (`0% -> 100%`) và hộp thoại chọn file.
#    - Thiết kế class `ConsoleCLI`: dùng mã điều khiển ANSI `\r\033[K` + `print_lock`.
#    - Chủ trì kiểm thử tích hợp, chụp gói tin Wireshark và tổng hợp Báo cáo.
#
# 3. QUY TẮC KHI CHỈNH SỬA CODE:
#    - ĐƯỢC TỰ DO SỬA / THÊM HÀM (Không cần báo ai): Thay đổi màu sắc, font chữ, bố cục
#      cửa sổ, thêm nút bấm/icon trang trí, nâng cấp `MockController` để tự test.
#    - CẦN BÁO CHO BẠN B NẾU SỬA: Khi muốn thêm tính năng mới cần gọi hàm mới trong
#      `ChatController` hoặc thay đổi tham số của `ui_callbacks`.
# ==============================================================================

import os
import sys
import time
import threading
from tkinter import filedialog
import customtkinter as ctk

from shared_models import Peer, ChatMessage, UDP_PORT, format_file_size


# ==============================================================================
# PHẦN 1: BỘ XỬ LÝ CÂU LỆNH DÒNG LỆNH (DÙNG CHUNG CHO CẢ GUI VÀ CONSOLE CLI)
# ==============================================================================
HELP_TEXT = (
    "[*] Available commands (Section 4.1):\n"
    "  /list                   - Show online users with number, name, IP and status\n"
    "  /chat <name|number>     - Open a chat with the selected user (TCP connection)\n"
    "  <any text>              - Send a message to the current chat partner\n"
    "  /send <file>            - Send a file to the current chat partner\n"
    "  /leave                  - Close the current chat\n"
    "  /status <online|away>   - Change your status (sent via UDP)\n"
    "  /help                   - Show all commands\n"
    "  /quit                   - Exit the program"
)


def handle_command_or_text(raw_input: str, controller, print_notice_fn, quit_fn):
    """
    Hàm kiểm tra xem chuỗi người dùng vừa nhập là câu lệnh (bắt đầu bằng dấu '/')
    hay là tin nhắn chat thông thường (Mục 4.1).
    """
    text = raw_input.strip()
    if not text:
        return

    # 1. Nếu KHÔNG bắt đầu bằng dấu '/' -> Gửi như tin nhắn chat bình thường
    if not text.startswith("/"):
        controller.send_chat_message(text)
        return

    # 2. Nếu bắt đầu bằng dấu '/' -> Tách tên lệnh và tham số
    parts = text.split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/list":
        peers = controller.get_online_peers_list()
        if not peers:
            print_notice_fn("[*] No other users are currently online.")
        else:
            lines = ["[*] Online users:"]
            for idx, p in enumerate(peers, start=1):
                unread = controller.get_unread_count(p.peer_id)
                unread_tag = f"  [{unread} unread]" if unread > 0 else ""
                # Định dạng giống hệt Mục 4.2 trong PDF của thầy:
                # 1. Minh   (192.168.1.12)  online
                lines.append(
                    f"  {idx}. {p.name:<10} ({p.ip}:{p.tcp_port})  {p.status}{unread_tag}"
                )
            print_notice_fn("\n".join(lines))

    elif cmd == "/chat":
        controller.start_chat_with(arg)

    elif cmd == "/send":
        controller.send_file(arg)

    elif cmd == "/leave":
        controller.leave_current_chat()

    elif cmd == "/status":
        controller.change_status(arg)

    elif cmd == "/help":
        print_notice_fn(HELP_TEXT)

    elif cmd == "/quit":
        quit_fn()

    else:
        # MỤC 5.3 ERROR HANDLING: "Invalid commands: show a short help message."
        print_notice_fn(f"[*] Unknown command '{cmd}'. Type /help to see all available commands.")


# ==============================================================================
# PHẦN 2: GIAO DIỆN ĐỒ HỌA HIỆN ĐẠI VỚI CUSTOMTKINTER (DARK MODE)
# ==============================================================================
class LanChatGUI(ctk.CTk):
    """
    Cửa sổ ứng dụng LAN Chat & File Sharing thiết kế bằng CustomTkinter.
    Hỗ trợ vừa bấm nút trực quan bằng chuột, vừa gõ lệnh /list, /chat, /send...
    """

    def __init__(self, my_name: str, my_tcp_port: int, controller_factory):
        super().__init__()

        self.my_name = my_name
        self.my_tcp_port = my_tcp_port

        # Thiết lập giao diện Dark Mode hiện đại
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(f"LAN Chat & File Sharing — {self.my_name} (TCP: {self.my_tcp_port} | UDP: {UDP_PORT})")
        self.geometry("950x620")
        self.minsize(780, 500)

        # Dựng bố cục các khung trên màn hình
        self._build_layout()

        # Tạo Controller (có thể là ChatController thật của bạn B, hoặc MockController khi test)
        self.controller = controller_factory(
            ui_callbacks={
                # Dùng self.after(0, ...) để mọi cập nhật từ luồng mạng đều chạy an toàn trên luồng GUI
                "on_system_notice": lambda msg: self.after(0, self.append_system_notice, msg),
                "on_chat_message": lambda s, t, me: self.after(0, self.append_chat_message, s, t, me),
                "on_peers_updated": lambda peers: self.after(0, self.refresh_peer_sidebar, peers),
                "on_partner_changed": lambda p, hist: self.after(0, self.on_partner_changed, p, hist),
                "on_file_progress": lambda d, fn, sz, pct, done: self.after(
                    0, self.update_file_progress, d, fn, sz, pct, done
                ),
            }
        )

        # Xử lý khi bấm nút X đóng cửa sổ
        self.protocol("WM_DELETE_WINDOW", self.on_quit)

        # In thông báo khởi động giống mẫu Mục 4.2 của thầy
        self.append_system_notice(f"[*] Listening on TCP port {self.my_tcp_port}")
        self.append_system_notice(f"[*] Broadcasting presence on UDP port {UDP_PORT}")
        self.append_system_notice("[*] Tip: Click a user on the left to chat, or type /help below.")

        # Bắt đầu chạy hệ thống
        self.controller.start()

    def _build_layout(self):
        """Chia cửa sổ thành 2 cột: Cột trái (Danh sách Online) và Cột phải (Khung Chat & Gửi File)."""
        self.grid_columnconfigure(0, weight=0, minsize=260)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ----------------------------------------------------------------------
        # 1. THANH TIÊU ĐỀ TRÊN CÙNG (HEADER BAR)
        # ----------------------------------------------------------------------
        self.header_frame = ctk.CTkFrame(self, height=52, corner_radius=0)
        self.header_frame.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.header_frame.grid_columnconfigure(1, weight=1)

        self.user_badge = ctk.CTkLabel(
            self.header_frame,
            text=f"👤 {self.my_name}  (TCP Port: {self.my_tcp_port})",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.user_badge.grid(row=0, column=0, padx=16, pady=12, sticky="w")

        # Nút gạt đổi trạng thái Online / Away (Mục 3.2)
        status_box = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        status_box.grid(row=0, column=2, padx=16, pady=8, sticky="e")

        ctk.CTkLabel(status_box, text="My Status:", font=ctk.CTkFont(size=13)).pack(
            side="left", padx=(0, 8)
        )
        self.status_switch = ctk.CTkSegmentedButton(
            status_box,
            values=["online", "away"],
            command=self._on_status_segmented_clicked,
            width=140,
        )
        self.status_switch.set("online")
        self.status_switch.pack(side="left")

        # ----------------------------------------------------------------------
        # 2. CỘT BÊN TRÁI: DANH SÁCH NGƯỜI DÙNG ONLINE (SIDEBAR)
        # ----------------------------------------------------------------------
        self.sidebar_frame = ctk.CTkFrame(self, width=260, corner_radius=10)
        self.sidebar_frame.grid(row=1, column=0, padx=(12, 6), pady=12, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(1, weight=1)
        self.sidebar_frame.grid_columnconfigure(0, weight=1)

        self.peers_title = ctk.CTkLabel(
            self.sidebar_frame,
            text="ONLINE PEERS (0)",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.peers_title.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")

        # Khung cuộn chứa các nút tên bạn bè
        self.peers_scroll = ctk.CTkScrollableFrame(self.sidebar_frame, corner_radius=8)
        self.peers_scroll.grid(row=1, column=0, padx=10, pady=6, sticky="nsew")
        self.peers_scroll.grid_columnconfigure(0, weight=1)

        self.btn_list_cmd = ctk.CTkButton(
            self.sidebar_frame,
            text="Print /list in Console",
            height=32,
            fg_color="#334155",
            hover_color="#475569",
            command=lambda: self._submit_command("/list"),
        )
        self.btn_list_cmd.grid(row=2, column=0, padx=10, pady=(4, 10), sticky="ew")

        # ----------------------------------------------------------------------
        # 3. CỘT BÊN PHẢI: KHUNG CHAT, THANH TIẾN TRÌNH FILE & Ô NHẬP TIN NHẮN
        # ----------------------------------------------------------------------
        self.right_frame = ctk.CTkFrame(self, corner_radius=10)
        self.right_frame.grid(row=1, column=1, padx=(6, 12), pady=12, sticky="nsew")
        self.right_frame.grid_rowconfigure(1, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)

        # 3.1. Thanh thông tin người đang chat cùng + Nút /leave
        self.partner_bar = ctk.CTkFrame(self.right_frame, height=44, corner_radius=8)
        self.partner_bar.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        self.partner_bar.grid_columnconfigure(0, weight=1)

        self.partner_label = ctk.CTkLabel(
            self.partner_bar,
            text="💬 Not in a chat — Select a peer on the left or type /chat <name>",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.partner_label.grid(row=0, column=0, padx=12, pady=8, sticky="w")

        self.leave_btn = ctk.CTkButton(
            self.partner_bar,
            text="Leave (/leave)",
            width=110,
            height=28,
            fg_color="#991b1b",
            hover_color="#b91c1c",
            command=lambda: self._submit_command("/leave"),
        )
        self.leave_btn.grid(row=0, column=1, padx=10, pady=8, sticky="e")
        self.leave_btn.configure(state="disabled")

        # 3.2. Hộp văn bản hiển thị lịch sử Chat & Thông báo hệ thống
        self.chat_box = ctk.CTkTextbox(
            self.right_frame,
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word",
            state="disabled",
        )
        self.chat_box.grid(row=1, column=0, padx=12, pady=6, sticky="nsew")

        # 3.3. Thanh tiến trình gửi/nhận File (Progress Bar - Mục 3.4)
        self.progress_frame = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        self.progress_frame.grid(row=2, column=0, padx=12, pady=(2, 2), sticky="ew")
        self.progress_frame.grid_columnconfigure(1, weight=1)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="File Transfer: Idle",
            font=ctk.CTkFont(size=12),
            text_color="#94a3b8",
        )
        self.progress_label.grid(row=0, column=0, padx=(2, 10), sticky="w")

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, height=10)
        self.progress_bar.grid(row=0, column=1, sticky="ew", padx=(0, 4))
        self.progress_bar.set(0)

        # 3.4. Thanh nhập tin nhắn ở dưới cùng (Input Box + Nút chọn File + Nút Gửi)
        # Vì ô nhập này tách riêng với khung chat ở trên, khi có tin nhắn mới bay tới
        # chữ người dùng đang gõ ở đây KHÔNG BAO GIỜ bị mất hay bị vỡ dòng!
        self.input_frame = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        self.input_frame.grid(row=3, column=0, padx=12, pady=(6, 12), sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)

        self.msg_entry = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="Type a message or command (/list, /chat, /send, /status, /help, /quit)...",
            height=38,
            font=ctk.CTkFont(size=13),
        )
        self.msg_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.msg_entry.bind("<Return>", lambda event: self._on_send_clicked())

        self.file_btn = ctk.CTkButton(
            self.input_frame,
            text="📎 Send File",
            width=105,
            height=38,
            fg_color="#0284c7",
            hover_color="#0369a1",
            command=self._on_pick_file_clicked,
        )
        self.file_btn.grid(row=0, column=1, padx=(0, 8))

        self.send_btn = ctk.CTkButton(
            self.input_frame,
            text="Send ➤",
            width=90,
            height=38,
            command=self._on_send_clicked,
        )
        self.send_btn.grid(row=0, column=2)

    # --------------------------------------------------------------------------
    # CÁC HÀM CẬP NHẬT GIAO DIỆN
    # --------------------------------------------------------------------------
    def append_raw_line(self, line: str):
        """Thêm 1 dòng chữ vào khung chat và tự động cuộn xuống cuối."""
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", line + "\n")
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def append_system_notice(self, notice: str):
        self.append_raw_line(notice)

    def append_chat_message(self, sender_name: str, text: str, is_me: bool):
        self.append_raw_line(f"[{sender_name}] {text}")

    def refresh_peer_sidebar(self, peers: list):
        """Vẽ lại danh sách các nút bạn bè ở cột bên trái."""
        for widget in self.peers_scroll.winfo_children():
            widget.destroy()

        self.peers_title.configure(text=f"ONLINE PEERS ({len(peers)})")
        current_partner = self.controller.get_current_partner()
        current_id = current_partner.peer_id if current_partner else None

        for idx, peer in enumerate(peers, start=1):
            unread = self.controller.get_unread_count(peer.peer_id)
            dot = "🟢" if peer.status == "online" else "🟡"
            unread_badge = f"  🔔({unread})" if unread > 0 else ""

            btn_text = f"{idx}. {dot} {peer.name} ({peer.status}){unread_badge}\n    {peer.ip}:{peer.tcp_port}"
            is_selected = (peer.peer_id == current_id)

            btn = ctk.CTkButton(
                self.peers_scroll,
                text=btn_text,
                anchor="w",
                height=50,
                fg_color="#1d4ed8" if is_selected else "#1e293b",
                hover_color="#2563eb" if is_selected else "#334155",
                font=ctk.CTkFont(size=12, weight="bold" if unread > 0 or is_selected else "normal"),
                command=lambda name=peer.name: self._submit_command(f"/chat {name}"),
            )
            btn.grid(row=idx - 1, column=0, padx=4, pady=4, sticky="ew")

    def on_partner_changed(self, partner: Peer, history: list):
        """Cập nhật thanh tiêu đề khi đổi người chat hoặc rời phòng chat."""
        if partner is None:
            self.partner_label.configure(
                text="💬 Not in a chat — Select a peer on the left or type /chat <name>"
            )
            self.leave_btn.configure(state="disabled")
        else:
            self.partner_label.configure(
                text=f"💬 Chatting with: {partner.name} ({partner.ip}:{partner.tcp_port}) [{partner.status}]"
            )
            self.leave_btn.configure(state="normal")
        self.refresh_peer_sidebar(self.controller.get_online_peers_list())

    def update_file_progress(self, direction: str, filename: str, total_size: int, pct: int, done: bool):
        """Cập nhật thanh Progress Bar khi gửi hoặc nhận file (Mục 3.4)."""
        size_str = format_file_size(total_size)
        self.progress_bar.set(pct / 100.0)
        status_word = "Done!" if done else f"{pct}%"
        self.progress_label.configure(
            text=f"{direction} {filename} ({size_str}) ... {status_word}"
        )

    # --------------------------------------------------------------------------
    # CÁC SỰ KIỆN NÚT BẤM CỦA NGƯỜI DÙNG
    # --------------------------------------------------------------------------
    def _on_send_clicked(self):
        raw = self.msg_entry.get()
        if not raw.strip():
            return
        self.msg_entry.delete(0, "end")
        self._submit_command(raw)

    def _submit_command(self, raw_cmd: str):
        handle_command_or_text(raw_cmd, self.controller, self.append_system_notice, self.on_quit)
        # Đồng bộ lại nút gạt status nếu người dùng vừa gõ lệnh /status away
        if raw_cmd.strip().lower().startswith("/status"):
            current_st = getattr(self.controller.net, "my_status", "online")
            self.status_switch.set(current_st)

    def _on_status_segmented_clicked(self, value: str):
        self.controller.change_status(value)

    def _on_pick_file_clicked(self):
        if self.controller.get_current_partner() is None:
            self.append_system_notice("[*] Please select a user to chat with before sending a file.")
            return
        filepath = filedialog.askopenfilename(title="Select a file to send")
        if filepath:
            self.controller.send_file(filepath)

    def on_quit(self):
        self.controller.shutdown()
        self.destroy()


# ==============================================================================
# PHẦN 3: GIAO DIỆN CONSOLE DÒNG LỆNH (--cli) CHUẨN MỤC 4.3 CỦA THẦY
# ==============================================================================
class ConsoleCLI:
    """
    Chế độ chạy trên màn hình đen Terminal khi thêm tham số `--cli`.
    Thực hiện chính xác kỹ thuật ở Mục 4.3 (Typing While Messages Arrive):
      1. Xóa dòng đang gõ dở bằng mã ANSI: \\r\\033[K
      2. In tin nhắn mới đến lên dòng đó + xuống dòng \\n
      3. Vẽ lại dấu nhắc '> ' cùng với các chữ người dùng đang gõ dở trong bộ đệm!
    """

    def __init__(self, my_name: str, my_tcp_port: int, controller_factory):
        self.my_name = my_name
        self.my_tcp_port = my_tcp_port
        self.print_lock = threading.Lock()  # Khóa bảo vệ màn hình (Mục 4.3)
        self.input_buffer = []              # Lưu các ký tự người dùng đang gõ dở
        self.running = True

        # Bật hỗ trợ mã màu/xóa dòng ANSI trên Windows Terminal / CMD
        if os.name == "nt":
            os.system("")

        self.controller = controller_factory(
            ui_callbacks={
                "on_system_notice": self.safe_print,
                "on_chat_message": lambda s, t, me: self.safe_print(f"[{s}] {t}"),
                "on_peers_updated": lambda peers: None,
                "on_partner_changed": lambda p, hist: None,
                "on_file_progress": self._on_cli_file_progress,
            }
        )

    def safe_print(self, message: str):
        """
        In tin nhắn ra màn hình mà KHÔNG làm gãy dòng chữ người dùng đang gõ dở (Mục 4.3).
        """
        with self.print_lock:
            current_typed = "".join(self.input_buffer)
            # Bước 1: \r đưa con trỏ về đầu dòng, \033[K xóa sạch dòng hiện tại
            sys.stdout.write("\r\033[K")
            # Bước 2: In tin nhắn mới + xuống dòng
            sys.stdout.write(f"{message}\n")
            # Bước 3: Vẽ lại dấu nhắc '> ' và phần chữ người dùng đang gõ dở
            sys.stdout.write(f"> {current_typed}")
            sys.stdout.flush()

    def _on_cli_file_progress(self, direction: str, filename: str, total_size: int, pct: int, done: bool):
        if pct in (25, 50, 75) and not done:
            size_str = format_file_size(total_size)
            self.safe_print(f"[*] {direction} {filename} ({size_str}) ... {pct}%")

    def run(self):
        print(f"[*] Listening on TCP port {self.my_tcp_port}")
        print(f"[*] Broadcasting presence on UDP port {UDP_PORT}")
        self.controller.start()

        sys.stdout.write("> ")
        sys.stdout.flush()

        # Trên Windows: Đọc từng phím một bằng msvcrt.getwch() theo đúng gợi ý Mục 4.3 của thầy
        if os.name == "nt":
            import msvcrt

            while self.running:
                if msvcrt.kbhit():
                    ch = msvcrt.getwch()
                    # Phím đặc biệt (mũi tên, F1..F12) bắt đầu bằng \x00 hoặc \xe0 -> bỏ qua ký tự phụ
                    if ch in ("\x00", "\xe0"):
                        msvcrt.getwch()
                        continue
                    # Nhấn Enter (\r hoặc \n)
                    if ch in ("\r", "\n"):
                        with self.print_lock:
                            line = "".join(self.input_buffer)
                            self.input_buffer.clear()
                            sys.stdout.write("\n> ")
                            sys.stdout.flush()
                        handle_command_or_text(line, self.controller, self.safe_print, self.stop)
                    # Nhấn Backspace (\x08)
                    elif ch == "\x08":
                        with self.print_lock:
                            if self.input_buffer:
                                self.input_buffer.pop()
                                sys.stdout.write("\r\033[K> " + "".join(self.input_buffer))
                                sys.stdout.flush()
                    # Nhấn Ctrl+C
                    elif ch == "\x03":
                        self.stop()
                        break
                    else:
                        with self.print_lock:
                            self.input_buffer.append(ch)
                            sys.stdout.write(ch)
                            sys.stdout.flush()
                else:
                    time.sleep(0.02)
        else:
            # Dự phòng cho Linux/macOS
            while self.running:
                try:
                    line = input()
                    handle_command_or_text(line, self.controller, self.safe_print, self.stop)
                except EOFError:
                    self.stop()
                    break

    def stop(self):
        self.running = False
        self.controller.shutdown()
        print("\n[*] Exited program.")


# ==============================================================================
# PHẦN 4: BỘ GIẢ LẬP (MOCK CONTROLLER) ĐỂ THÀNH VIÊN C TỰ TEST GIAO DIỆN ĐỘC LẬP
# ==============================================================================
class MockController:
    """
    Bộ điều khiển giả lập có sẵn 3 người bạn ảo (Minh, Lan, Huy).
    Giúp Thành viên C bấm Run file `member_c_gui.py` là test được ngay mọi tính năng
    giao diện mà không cần đợi Thành viên A và B làm xong phần mạng!
    """

    def __init__(self, ui_callbacks: dict):
        self.ui = ui_callbacks
        self.net = type("DummyNet", (), {"my_status": "online"})()
        self.peers = {
            "192.168.1.12:6000": Peer("Minh", "192.168.1.12", 6000, "online"),
            "192.168.1.15:6001": Peer("Lan", "192.168.1.15", 6001, "away"),
            "192.168.1.20:6002": Peer("Huy", "192.168.1.20", 6002, "online"),
        }
        self.unread = {"192.168.1.20:6002": 1}
        self.histories = {
            "192.168.1.20:6002": [ChatMessage("Huy", "Chào bạn, cấu hình router xong rồi nhé!", False)]
        }
        self.current_id = None

    def start(self):
        self.ui["on_peers_updated"](self.get_online_peers_list())
        self.ui["on_system_notice"]("[*] [MOCK MODE] 3 virtual peers loaded (Minh, Lan, Huy).")

    def shutdown(self):
        pass

    def get_online_peers_list(self):
        return list(self.peers.values())

    def get_unread_count(self, peer_id: str) -> int:
        return self.unread.get(peer_id, 0)

    def get_current_partner(self):
        return self.peers.get(self.current_id)

    def change_status(self, new_status: str):
        if new_status in ("online", "away"):
            self.net.my_status = new_status
            self.ui["on_system_notice"](f"[*] Status changed to: {new_status}")

    def start_chat_with(self, target: str):
        peers = self.get_online_peers_list()
        chosen = None
        if target.isdigit() and 1 <= int(target) <= len(peers):
            chosen = peers[int(target) - 1]
        else:
            for p in peers:
                if p.name.lower() == target.lower():
                    chosen = p
                    break
        if not chosen:
            self.ui["on_system_notice"](f"[*] User '{target}' not found.")
            return
        self.current_id = chosen.peer_id
        unread = self.unread.pop(chosen.peer_id, 0)
        hist = self.histories.get(chosen.peer_id, [])
        if unread > 0:
            self.ui["on_system_notice"](f"[*] Switched to {chosen.name} — {unread} unread:")
            for m in hist[-unread:]:
                self.ui["on_chat_message"](m.sender_name, m.text, False)
        else:
            self.ui["on_system_notice"](f"[*] Connected to {chosen.name} ({chosen.ip}:{chosen.tcp_port})")
        self.ui["on_partner_changed"](chosen, hist)

    def send_chat_message(self, text: str):
        partner = self.get_current_partner()
        if not partner:
            self.ui["on_system_notice"]("[*] You are not in a chat. Click a peer or type /chat <name>.")
            return
        self.ui["on_chat_message"]("Me", text, True)

        # Tự động giả lập bạn ảo trả lời lại sau 1 giây
        def auto_reply():
            time.sleep(1.0)
            self.ui["on_chat_message"](partner.name, f"Đã nhận được tin: '{text}'!", False)

        threading.Thread(target=auto_reply, daemon=True).start()

    def leave_current_chat(self):
        partner = self.get_current_partner()
        if partner:
            self.current_id = None
            self.ui["on_system_notice"](f"[*] Left chat with {partner.name}.")
            self.ui["on_partner_changed"](None, [])

    def send_file(self, filepath: str):
        partner = self.get_current_partner()
        if not partner:
            self.ui["on_system_notice"]("[*] Select a chat partner first.")
            return
        fname = os.path.basename(filepath) or "slides.pdf"

        def simulate_transfer():
            for pct in range(0, 101, 20):
                self.ui["on_file_progress"]("Sending", fname, 2400000, pct, pct == 100)
                time.sleep(0.25)
            self.ui["on_system_notice"](f"[*] Sending {fname} (2.3 MB) ... 100% Done.")

        threading.Thread(target=simulate_transfer, daemon=True).start()


if __name__ == "__main__":
    print("=== [CHẾ ĐỘ TEST GIAO DIỆN ĐỘC LẬP CỦA THÀNH VIÊN C (MOCK MODE)] ===")
    app = LanChatGUI(my_name="Quan (MockUI)", my_tcp_port=5000, controller_factory=MockController)
    app.mainloop()
