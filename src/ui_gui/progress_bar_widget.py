# ui_gui/progress_bar_widget.py
from typing import Any, Dict, Optional
import customtkinter

try:
    from ui_gui.icon_loader import load_tinted_icon
except ImportError:
    from .icon_loader import load_tinted_icon


class ProgressBarWidget(customtkinter.CTkFrame):
    """
    Widget hiển thị tiến độ gửi ([TX]) và nhận ([RX]) tệp tin độc lập,
    hỗ trợ truyền nhận song song 2 chiều mà không ghi đè lẫn nhau.
    """

    def __init__(self, master: Any, **kwargs) -> None:
        """Khởi tạo 2 thanh tiến trình riêng biệt cho chiều gửi (TX) và chiều nhận (RX)."""
        super().__init__(master, **kwargs)

        self._current_theme: Optional[Dict[str, Any]] = None
        self._complete_icon = load_tinted_icon("complete.png", (16, 16), "#2CC985")

        self._tx_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.label = customtkinter.CTkLabel(
            self._tx_frame,
            text="",
            compound="right",
            font=customtkinter.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        self.label.pack(side="top", fill="x", padx=12, pady=(6, 2))
        self.progress_bar = customtkinter.CTkProgressBar(
            self._tx_frame,
            orientation="horizontal",
            mode="determinate",
        )
        self.progress_bar.set(0.0)
        self.progress_bar.pack(side="top", fill="x", expand=True, padx=12, pady=(2, 6))

        self._rx_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.rx_label = customtkinter.CTkLabel(
            self._rx_frame,
            text="",
            compound="right",
            font=customtkinter.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        self.rx_label.pack(side="top", fill="x", padx=12, pady=(6, 2))
        self.rx_progress_bar = customtkinter.CTkProgressBar(
            self._rx_frame,
            orientation="horizontal",
            mode="determinate",
        )
        self.rx_progress_bar.set(0.0)
        self.rx_progress_bar.pack(side="top", fill="x", expand=True, padx=12, pady=(2, 6))

        self._is_active: bool = False
        self._active_dirs: Dict[str, bool] = {"tx": False, "rx": False}
        self._hide_jobs: Dict[str, Any] = {"tx": None, "rx": None}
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

    def _hide_direction(self, dir_key: str) -> None:
        """Ẩn thanh tiến độ của một chiều ('tx' hoặc 'rx') và ẩn cả widget nếu cả 2 chiều đều xong."""
        self._hide_jobs[dir_key] = None
        self._active_dirs[dir_key] = False
        frame = self._tx_frame if dir_key == "tx" else self._rx_frame
        bar = self.progress_bar if dir_key == "tx" else self.rx_progress_bar
        lbl = self.label if dir_key == "tx" else self.rx_label
        bar.set(0.0)
        lbl.configure(text="", image=None)
        if frame.winfo_manager():
            frame.pack_forget()
        if not self._active_dirs["tx"] and not self._active_dirs["rx"]:
            mgr = self.winfo_manager()
            if mgr == "grid":
                self.grid_remove()
            elif mgr == "pack":
                self.pack_forget()
            self._is_active = False

    def update_progress(
        self,
        direction: str,
        filename: str,
        total_size: int,
        pct: int,
        done: bool,
    ) -> None:
        """Cập nhật thanh tiến trình tương ứng với chiều 'tx' (gửi) hoặc 'rx' (nhận)."""
        dir_key = "rx" if direction.lower() == "rx" else "tx"
        if self._hide_jobs[dir_key] is not None:
            self.after_cancel(self._hide_jobs[dir_key])
            self._hide_jobs[dir_key] = None

        if not self._is_active:
            if self.winfo_manager() == "grid" or (self.master and self.master.grid_slaves()):
                self.grid()
            else:
                self.pack(fill="x", padx=8, pady=4)
            self._is_active = True

        frame = self._tx_frame if dir_key == "tx" else self._rx_frame
        bar = self.progress_bar if dir_key == "tx" else self.rx_progress_bar
        lbl = self.label if dir_key == "tx" else self.rx_label

        if not self._active_dirs[dir_key]:
            frame.pack(side="top", fill="x")
            self._active_dirs[dir_key] = True

        pct_clamped = max(0, min(100, pct))
        bar.set(pct_clamped / 100.0)

        dir_tag = dir_key.upper()
        size_str = self._format_size(total_size)
        text_color = self._current_theme.get("text_main", "#ffffff") if self._current_theme else "#ffffff"

        if done:
            lbl.configure(
                text=f"[{dir_tag}] {filename} ({size_str}) - Hoàn tất 100%  ",
                image=self._complete_icon,
                text_color="#2CC985",
            )
            self._hide_jobs[dir_key] = self.after(3000, lambda k=dir_key: self._hide_direction(k))
        else:
            lbl.configure(
                text=f"[{dir_tag}] {filename} ({size_str}) - {pct_clamped}%",
                image=None,
                text_color=text_color,
            )

    def reset_and_hide(self) -> None:
        """Ẩn toàn bộ thanh tiến trình khi hoàn tất hoặc lỗi và reset giá trị về 0."""
        for k in ("tx", "rx"):
            if self._hide_jobs[k] is not None:
                try:
                    self.after_cancel(self._hide_jobs[k])
                except Exception:
                    pass
                self._hide_jobs[k] = None
            self._active_dirs[k] = False
        self.progress_bar.set(0.0)
        self.rx_progress_bar.set(0.0)
        self.label.configure(text="", image=None)
        self.rx_label.configure(text="", image=None)
        if self._tx_frame.winfo_manager():
            self._tx_frame.pack_forget()
        if self._rx_frame.winfo_manager():
            self._rx_frame.pack_forget()
        mgr = self.winfo_manager()
        if self._is_active or mgr:
            if mgr == "grid":
                self.grid_remove()
            elif mgr == "pack":
                self.pack_forget()
            self._is_active = False

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """Cập nhật màu sắc của ProgressBarWidget theo Theme."""
        self._current_theme = theme
        card_bg = theme.get("card_bg", "#2b2b2b")
        fill_color = theme.get("progress_fill", "#1f538d")
        text_color = theme.get("text_main", "#ffffff")

        self.configure(fg_color=card_bg)
        self.progress_bar.configure(progress_color=fill_color)
        self.rx_progress_bar.configure(progress_color=fill_color)
        self.label.configure(text_color=text_color)
        self.rx_label.configure(text_color=text_color)
