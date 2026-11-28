"""
Module: ui_gui/progress_bar_widget.py
Mục đích: Widget thanh tiến trình phần trăm truyền/nhận file (CTkProgressBar).
Bổ sung: Hỗ trợ đổi Theme động (apply_theme).

Thư viện cần dùng (Imports):
- `customtkinter`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `ProgressBarWidget(customtkinter.CTkFrame)`:
• `__init__(master: Any, **kwargs)`
  - Khởi tạo thanh tiến trình và nhãn hiển thị tiến độ.
• `update_progress(direction: str, filename: str, total_size: int, pct: int, done: bool) -> None`
  - Cập nhật độ dài thanh tiến trình từ 0.0 đến 1.0, hiển thị nhãn: `[TX/RX] <filename> (2.4 MB) - 45%`.
• `reset_and_hide() -> None`
  - Ẩn thanh tiến trình khi hoàn tất hoặc lỗi.
• `apply_theme(theme: Dict[str, Any]) -> None`
  - Cập nhật màu sắc của thanh tiến trình theo Theme.
"""

from typing import Any, Dict, Optional
import customtkinter

try:
    from ui_gui.icon_loader import load_tinted_icon
except ImportError:
    from .icon_loader import load_tinted_icon


class ProgressBarWidget(customtkinter.CTkFrame):
    """
    Widget chuyên biệt hiển thị tiến độ gửi hoặc nhận tệp tin (File Transfer Progress).
    Tích hợp thanh tiến trình CTkProgressBar và nhãn thông tin dung lượng/phần trăm.
    """

    def __init__(self, master: Any, **kwargs) -> None:
        """
        Khởi tạo thanh tiến trình và nhãn hiển thị tiến độ.
        """
        super().__init__(master, **kwargs)

        self._current_theme: Optional[Dict[str, Any]] = None
        self._complete_icon = load_tinted_icon("complete.png", (16, 16), "#2CC985")

        # Nhãn hiển thị thông tin chi tiết: [TX/RX] <filename> (<size>) - <pct>%
        self.label = customtkinter.CTkLabel(
            self,
            text="",
            compound="right",
            font=customtkinter.CTkFont(size=12, weight="bold"),
            anchor="w"
        )
        self.label.pack(side="top", fill="x", padx=12, pady=(6, 2))

        # Thanh tiến trình phần trăm (0.0 -> 1.0)
        self.progress_bar = customtkinter.CTkProgressBar(
            self,
            orientation="horizontal",
            mode="determinate"
        )
        self.progress_bar.set(0.0)
        self.progress_bar.pack(side="top", fill="x", expand=True, padx=12, pady=(2, 8))

        self._is_active: bool = False
        self._auto_hide_id: Any = None
        self.reset_and_hide()

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Định dạng byte sang dạng đọc thân thiện (B, KB, MB, GB)."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

    def update_progress(
        self,
        direction: str,
        filename: str,
        total_size: int,
        pct: int,
        done: bool
    ) -> None:
        """
        Cập nhật độ dài thanh tiến trình từ 0.0 đến 1.0,
        hiển thị nhãn: `[TX/RX] <filename> (2.4 MB) - 45%`.
        Khi `done=True`, hiển thị trạng thái hoàn tất và tự động ẩn sau 3 giây.
        """
        if self._auto_hide_id is not None:
            self.after_cancel(self._auto_hide_id)
            self._auto_hide_id = None

        if not self._is_active:
            if self.winfo_manager() == "grid" or (self.master and self.master.grid_slaves()):
                self.grid()
            else:
                self.pack(fill="x", padx=8, pady=4)
            self._is_active = True

        pct_clamped = max(0, min(100, pct))
        progress_val = pct_clamped / 100.0
        self.progress_bar.set(progress_val)

        dir_tag = direction.upper()
        size_str = self._format_size(total_size)

        text_color = "#ffffff"
        if self._current_theme:
            text_color = self._current_theme.get("text_main", "#ffffff")

        if done:
            self.label.configure(
                text=f"[{dir_tag}] {filename} ({size_str}) - Hoàn tất 100%  ",
                image=self._complete_icon,
                text_color="#2CC985"
            )
            self._auto_hide_id = self.after(3000, self.reset_and_hide)
        else:
            self.label.configure(
                text=f"[{dir_tag}] {filename} ({size_str}) - {pct_clamped}%",
                image=None,
                text_color=text_color
            )

    def reset_and_hide(self) -> None:
        """
        Ẩn thanh tiến trình khi hoàn tất hoặc lỗi và reset giá trị về 0.
        """
        self.progress_bar.set(0.0)
        self.label.configure(text="", image=None)
        mgr = self.winfo_manager()
        if self._is_active or mgr:
            if mgr == "grid":
                self.grid_remove()
            elif mgr == "pack":
                self.pack_forget()
            self._is_active = False
        self._auto_hide_id = None

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật màu sắc của ProgressBarWidget theo Theme.
        """
        self._current_theme = theme
        card_bg = theme.get("card_bg", "#2b2b2b")
        fill_color = theme.get("progress_fill", "#1f538d")
        text_color = theme.get("text_main", "#ffffff")

        self.configure(fg_color=card_bg)
        self.progress_bar.configure(progress_color=fill_color)
        self.label.configure(text_color=text_color)
