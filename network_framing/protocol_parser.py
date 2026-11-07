"""
Module: network_framing/protocol_parser.py
Mục đích: Phân tích header và cấu trúc lệnh từ dữ liệu nhận qua socket.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Dữ liệu chuỗi byte hoặc tiền tố bản tin đọc được từ `socket_reader.py`.
- Đầu ra (Output):
    + Tuple định danh kiểu bản tin và dữ liệu tương ứng:
        * (frame_type: str, payload_info: dict / tuple)
        * Ví dụ: ("MSG", length: int), ("FILE", (filename: str, file_size: int)), ("PEER", (name: str, port: int)), ("BYE", None)
"""

