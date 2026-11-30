# ui_cli/ansi_display.py
import os
import sys
import threading


def enable_windows_ansi() -> None:
    """Kích hoạt hỗ trợ chuỗi điều khiển ANSI (VT100) trên Windows Console."""
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        os.system("")


def clear_current_line() -> None:
    """Sử dụng mã ANSI `[K` để xóa sạch dòng hiện tại con trỏ đang đứng."""
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def redraw_prompt(current_buffer: str, prompt: str = "> ") -> None:
    """Vẽ lại dòng dấu nhắc và bộ đệm ký tự người dùng đang gõ."""
    sys.stdout.write(f"\r\033[K{prompt}{current_buffer}")
    sys.stdout.flush()


def print_message_clean(
    text: str,
    current_buffer: str,
    print_lock: threading.Lock,
    prompt: str = "> ",
) -> None:
    """Xóa dòng đang gõ dở (`[K`), in dòng tin nhắn mới đến,"""
    with print_lock:
        clear_current_line()
        sys.stdout.write(f"{text}\n")
        redraw_prompt(current_buffer, prompt=prompt)
