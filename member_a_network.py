# ==============================================================================
# FILE CỦA THÀNH VIÊN A: member_a_network.py
# VAI TRÒ: Chuyên gia Mạng & Giao thức (UDP Discovery + TCP Framing + Server)
# ==============================================================================
# 1. MỤC TIÊU & MỤC ĐÍCH CỦA THÀNH VIÊN A:
#    - Đảm bảo máy tính giao tiếp qua mạng LAN bằng cả UDP (nhanh, phát quảng bá
#      cổng 9999) và TCP (tin cậy, truyền tin nhắn và file không mất byte nào).
#    - Giải quyết bài toán cốt lõi của TCP (Byte Stream): Đóng khung bản tin
#      (Message Framing - Mục 5.2) bằng `recv_exact()` và `recv_until_pipe()`
#      để chống dính gói (sticky packets) và chống xé gói (fragmentation).
#
# 2. TRÁCH NHIỆM CỤ THỂ TRONG DỰ ÁN:
#    - Phát bản tin UDP `HELLO|<name>|<tcp_port>|<status>` mỗi 3 giây (Mục 3.1).
#    - Lắng nghe cổng UDP 9999 để phát hiện bạn bè đang online/away (Mục 3.1 & 3.2).
#    - Mở cổng TCP Server đón kết nối mới và đọc các gói `PEER`, `MSG`, `FILE`, `BYE`.
#    - Lưu file nhận được vào thư mục `downloads/`, tự xóa file `.part` nếu đứt mạng (Mục 5.3).
#
# 3. QUY TẮC KHI CHỈNH SỬA CODE:
#    - ĐƯỢC TỰ DO SỬA / THÊM HÀM (Không cần báo ai): Thêm các hàm tiện ích nội bộ
#      (log gói tin, kiểm tra hợp lệ, tối ưu vòng lặp đọc/ghi, sửa khối test cuối file).
#    - CẦN BÁO CHO BẠN B NẾU SỬA: Tên class `NetworkEngine`, các hàm `start()`,
#      `stop()`, `broadcast_now()`, `pack_...()` và tên các khóa trong `callbacks`.
# ==============================================================================

import os
import socket
import threading
import time
from shared_models import (
    UDP_PORT,
    BROADCAST_INTERVAL,
    CHUNK_SIZE,
    ensure_download_dir,
    format_file_size,
)


# ==============================================================================
# PHẦN 1: CÁC HÀM ĐÓNG GÓI & ĐỌC GÓI TIN TCP (MESSAGE FRAMING - MỤC 5.2)
# ==============================================================================
# Tại sao cần phần này?
# Vì TCP truyền dữ liệu như một dòng nước chảy liên tục (Byte Stream).
# Nếu không đọc chính xác từng byte theo độ dài <length>, tin nhắn sẽ bị dính vào
# nhau hoặc bị cắt làm đôi!

def recv_exact(sock: socket.socket, num_bytes: int) -> bytes:
    """
    Hàm đọc CHÍNH XÁC `num_bytes` từ ổ cắm TCP (loop on recv() until all bytes arrive).
    Đúng theo yêu cầu Mục 5.2 của thầy:
    "The receiver must read exactly <length> or <size> bytes (loop on recv() until all bytes arrive)."
    """
    buffer = bytearray()
    while len(buffer) < num_bytes:
        # Mỗi lần chỉ đọc tối đa số byte còn thiếu (không bao giờ đọc lố sang gói tin sau!)
        remaining = num_bytes - len(buffer)
        chunk = sock.recv(min(CHUNK_SIZE, remaining))
        if not chunk:
            # Nếu recv() trả về rỗng b"" nghĩa là phía bên kia đã rút dây mạng hoặc tắt app
            raise ConnectionError("Peer closed the TCP connection abruptly.")
        buffer.extend(chunk)
    return bytes(buffer)


def recv_until_pipe(sock: socket.socket, max_len: int = 256) -> str:
    """
    Đọc từng byte một cho đến khi gặp dấu gạch đứng '|' (dùng để đọc phần Header).
    Ví dụ: Với gói "MSG|12|Xin chào", gọi hàm này lần 1 được "MSG", lần 2 được "12".
    Con trỏ đọc sẽ dừng lại ngay ở chữ 'X' đầu tiên của phần nội dung!
    """
    buffer = bytearray()
    while len(buffer) < max_len:
        one_byte = sock.recv(1)
        if not one_byte:
            raise ConnectionError("Socket closed while reading frame header.")
        if one_byte == b"|":
            return buffer.decode("utf-8", errors="replace").strip()
        buffer.extend(one_byte)
    raise ValueError("Invalid protocol header: too long without '|' delimiter.")


def pack_peer_handshake(my_name: str, my_tcp_port: int) -> bytes:
    """
    Tạo gói tin tự giới thiệu tên và cổng TCP khi vừa mở kết nối TCP tới bạn bè.
    Cấu trúc: PEER|<name>|<tcp_port>|
    """
    return f"PEER|{my_name}|{my_tcp_port}|".encode("utf-8")


def pack_chat_message(text: str) -> bytes:
    """
    Đóng gói tin nhắn chữ theo đúng chuẩn Mục 5.2:
    MSG|<length>|<utf-8 text>
    Lưu ý quan trọng: <length> phải là số byte sau khi encode('utf-8'),
    vì tiếng Việt có dấu (như 'à', 'ộ') tốn 2-3 bytes cho 1 chữ cái!
    """
    payload_bytes = text.encode("utf-8")
    header_bytes = f"MSG|{len(payload_bytes)}|".encode("utf-8")
    return header_bytes + payload_bytes


def pack_bye_message() -> bytes:
    """
    Đóng gói tín hiệu rời cuộc trò chuyện theo đúng Mục 5.2:
    BYE|
    """
    return b"BYE|"


def pack_file_header(filename: str, file_size: int) -> bytes:
    """
    Đóng gói phần đầu của gói gửi File theo đúng Mục 5.2:
    FILE|<filename>|<size_in_bytes>|
    (Phần <raw file bytes> sẽ được đọc từng cục 64KB và gửi nối tiếp ngay sau header này)
    """
    # Chỉ lấy tên file (VD: "C:/Users/slides.pdf" -> "slides.pdf") và bỏ dấu '|' nếu có
    safe_name = os.path.basename(filename).replace("|", "_")
    return f"FILE|{safe_name}|{file_size}|".encode("utf-8")


def get_all_local_ips() -> set:
    """
    Lấy tất cả địa chỉ IPv4 của chiếc máy tính này (bao gồm 127.0.0.1, IP Wi-Fi,
    IP Radmin VPN / VMware / WSL...).
    Giúp:
      1. Nhận diện chính xác các cửa sổ chạy trên cùng 1 máy để không bị hiện trùng 2 lần.
      2. Phát gói UDP Broadcast ra tất cả các card mạng đang bật.
    """
    ips = {"127.0.0.1"}
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip:
                ips.add(ip)
    except Exception:
        pass
    try:
        temp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        temp_sock.connect(("8.8.8.8", 80))
        ips.add(temp_sock.getsockname()[0])
        temp_sock.close()
    except Exception:
        pass
    return ips



# ==============================================================================
# PHẦN 2: CLASS NETWORK ENGINE (QUẢN LÝ CÁC LUỒNG UDP VÀ TCP SERVER)
# ==============================================================================
class NetworkEngine:
    """
    Class này gom toàn bộ phần việc của Thành viên A:
      - Luồng 1 (UDP Broadcaster): Cứ 3 giây phát HELLO|<name>|<tcp_port>|<status>
      - Luồng 2 (UDP Listener)   : Lắng nghe cổng 9999 để phát hiện bạn bè
      - Luồng 3 (TCP Acceptor)   : Mở cổng TCP của mình chờ bạn bè kết nối vào
      - Luồng 4 (TCP Receiver)   : Nhận tin nhắn MSG, nhận FILE vào downloads/, nhận BYE
    """

    def __init__(self, my_name: str, my_tcp_port: int, callbacks: dict, udp_port: int = UDP_PORT):
        self.my_name = my_name
        self.my_tcp_port = int(my_tcp_port)
        self.udp_port = int(udp_port)
        self.my_status = "online"  # Trạng thái hiện tại: "online" hoặc "away"
        self.running = False

        # `callbacks` là từ điển chứa các hàm của Thành viên B truyền sang.
        # Khi A nhận được gói tin từ mạng, A chỉ việc gọi hàm trong `callbacks` để báo cho B!
        self.callbacks = callbacks

        # Các ổ cắm (sockets) chính
        self.udp_listen_sock = None
        self.tcp_server_sock = None

    # --------------------------------------------------------------------------
    # KHỞI ĐỘNG VÀ DỪNG HỆ THỐNG MẠNG
    # --------------------------------------------------------------------------
    def start(self):
        """Khởi chạy cả 3 luồng nền: UDP Listener, UDP Broadcaster, và TCP Acceptor."""
        self.running = True

        # 1. Mở cổng TCP lắng nghe trước để đảm bảo cổng không bị trùng
        self.tcp_server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp_server_sock.bind(("", self.my_tcp_port))
        self.tcp_server_sock.listen(10)

        # 2. Mở cổng UDP 9999 lắng nghe Broadcast
        self.udp_listen_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Bật SO_REUSEADDR theo đúng Mục 9 (Hints) để chạy được nhiều cửa sổ trên 1 PC
        self.udp_listen_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                self.udp_listen_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        self.udp_listen_sock.bind(("", self.udp_port))

        # 3. Tạo và chạy 3 nhân viên (Threads) làm việc ngầm (daemon=True)
        threading.Thread(target=self._udp_listener_loop, daemon=True, name="UDP-Listener").start()
        threading.Thread(target=self._udp_broadcaster_loop, daemon=True, name="UDP-Broadcaster").start()
        threading.Thread(target=self._tcp_acceptor_loop, daemon=True, name="TCP-Acceptor").start()

    def stop(self):
        """Dừng toàn bộ các luồng mạng khi người dùng gõ /quit hoặc đóng cửa sổ."""
        self.running = False
        # Phát 1 gói báo offline ngay lập tức (hỗ trợ cập nhật nhanh trên LAN)
        self._send_udp_packet(f"BYE_UDP|{self.my_name}|{self.my_tcp_port}")

        for s in (self.udp_listen_sock, self.tcp_server_sock):
            if s:
                try:
                    s.close()
                except Exception:
                    pass

    # --------------------------------------------------------------------------
    # LUỒNG 1: UDP BROADCASTER (Mục 3.1 - Phát HELLO mỗi 3 giây)
    # --------------------------------------------------------------------------
    def _send_udp_packet(self, message: str):
        """Hàm phụ trợ: Phát 1 chuỗi văn bản ra toàn mạng LAN qua UDP."""
        data = message.encode("utf-8")
        bcast_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        bcast_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        # Danh sách các địa chỉ Broadcast cần phát tới:
        # - 255.255.255.255: Toàn mạng LAN
        # - 127.255.255.255: Cho phép nhiều cửa sổ trên cùng 1 máy tự thấy nhau kể cả khi tắt Wi-Fi (Mục 9b)
        targets = {"255.255.255.255", "127.255.255.255"}
        for ip in get_all_local_ips():
            if not ip.startswith("127."):
                parts = ip.split(".")
                if len(parts) == 4:
                    # Thêm địa chỉ Broadcast riêng của từng card mạng đang có (Wi-Fi, Radmin, Ethernet...)
                    targets.add(f"{parts[0]}.{parts[1]}.{parts[2]}.255")

        for addr in targets:
            try:
                bcast_sock.sendto(data, (addr, self.udp_port))
            except OSError:
                pass
        bcast_sock.close()

    def broadcast_now(self):
        """Phát ngay lập tức bản tin HELLO (dùng khi mới bật app hoặc vừa đổi /status)."""
        packet = f"HELLO|{self.my_name}|{self.my_tcp_port}|{self.my_status}"
        self._send_udp_packet(packet)

    def _udp_broadcaster_loop(self):
        """Vòng lặp cứ 3 giây phát loa UDP 1 lần."""
        while self.running:
            self.broadcast_now()
            time.sleep(BROADCAST_INTERVAL)

    # --------------------------------------------------------------------------
    # LUỒNG 2: UDP LISTENER (Mục 3.1 - Nghe cổng 9999)
    # --------------------------------------------------------------------------
    def _udp_listener_loop(self):
        """Vòng lặp ngồi trực ở cổng UDP 9999 để nhận gói HELLO từ các máy khác."""
        local_ips = get_all_local_ips()
        while self.running:
            try:
                data, addr = self.udp_listen_sock.recvfrom(1024)
            except OSError:
                break  # Socket đã đóng khi thoát app

            sender_ip = addr[0]
            text = data.decode("utf-8", errors="replace").strip()
            parts = text.split("|")

            # Trường hợp 1: Gói tin chuẩn HELLO|<name>|<tcp_port>|<status>
            if len(parts) >= 4 and parts[0] == "HELLO":
                name = parts[1].strip()
                try:
                    tcp_port = int(parts[2].strip())
                except ValueError:
                    continue
                status = parts[3].strip().lower()

                # BỎ QUA GÓI TIN DO CHÍNH MÌNH PHÁT RA (Loopback echo)
                if tcp_port == self.my_tcp_port and (
                    sender_ip in local_ips or name == self.my_name
                ):
                    continue

                # Nếu test nhiều cửa sổ trên cùng 1 máy, chuẩn hóa IP về 127.0.0.1 để không bị nhân đôi
                if sender_ip in local_ips:
                    sender_ip = "127.0.0.1"

                # Báo cho Thành viên B cập nhật danh sách Online
                if "on_peer_hello" in self.callbacks:
                    self.callbacks["on_peer_hello"](name, sender_ip, tcp_port, status)

            # Trường hợp 2: Gói tin báo thoát nhanh BYE_UDP|<name>|<tcp_port>
            elif len(parts) >= 3 and parts[0] == "BYE_UDP":
                name = parts[1].strip()
                try:
                    tcp_port = int(parts[2].strip())
                except ValueError:
                    continue
                if sender_ip in local_ips:
                    sender_ip = "127.0.0.1"
                if "on_peer_bye_udp" in self.callbacks:
                    self.callbacks["on_peer_bye_udp"](name, sender_ip, tcp_port)

    # --------------------------------------------------------------------------
    # LUỒNG 3: TCP ACCEPTOR (Mục 5.1 - Chờ kết nối TCP mới đến)
    # --------------------------------------------------------------------------
    def _tcp_acceptor_loop(self):
        """Đứng trực ở cổng TCP của mình, ai kết nối tới thì tạo 1 luồng TCP Receiver riêng."""
        local_ips = get_all_local_ips()
        while self.running:
            try:
                client_sock, addr = self.tcp_server_sock.accept()
            except OSError:
                break

            peer_ip = "127.0.0.1" if addr[0] in local_ips else addr[0]
            # Tạo Luồng 4 (TCP Receiver) cho kết nối mới này
            self.start_receiver_thread(client_sock, peer_ip, peer_name=None, peer_tcp_port=None)

    def start_receiver_thread(self, sock: socket.socket, peer_ip: str, peer_name=None, peer_tcp_port=None):
        """Khởi tạo 1 luồng riêng chuyên đọc dữ liệu (MSG / FILE / BYE) từ 1 ổ cắm TCP."""
        t = threading.Thread(
            target=self._tcp_receiver_loop,
            args=(sock, peer_ip, peer_name, peer_tcp_port),
            daemon=True,
            name=f"TCP-Recv-{peer_ip}",
        )
        t.start()

    # --------------------------------------------------------------------------
    # LUỒNG 4: TCP RECEIVER (Mục 5.1 & 5.2 - Giải mã MSG, FILE, BYE)
    # --------------------------------------------------------------------------
    def _tcp_receiver_loop(self, sock: socket.socket, peer_ip: str, peer_name=None, peer_tcp_port=None):
        """
        Vòng lặp đọc từng Frame trên đường ống TCP:
          - PEER|<name>|<port>|
          - MSG|<length>|<utf-8 text>
          - FILE|<filename>|<size_in_bytes>|<raw file bytes>
          - BYE|
        """
        is_file_only_channel = False
        try:
            while self.running:
                frame_type = recv_until_pipe(sock)

                # 1. Bản tin định danh người kết nối: PEER|<name>|<port>|
                if frame_type == "PEER":
                    peer_name = recv_until_pipe(sock)
                    port_str = recv_until_pipe(sock)
                    peer_tcp_port = int(port_str) if port_str.isdigit() else 0
                    # Báo cho Thành viên B lưu socket này vào danh sách kết nối đang mở
                    if "on_incoming_connection" in self.callbacks:
                        self.callbacks["on_incoming_connection"](
                            sock, peer_name, peer_ip, peer_tcp_port
                        )

                # 2. Bản tin Tin nhắn Chat: MSG|<length>|<utf-8 text>
                elif frame_type == "MSG":
                    length_str = recv_until_pipe(sock)
                    length = int(length_str)
                    payload_bytes = recv_exact(sock, length)
                    text = payload_bytes.decode("utf-8", errors="replace")

                    # Nếu test bằng công cụ netcat (không gửi PEER trước), tự tìm tên theo IP
                    sender_label = peer_name or peer_ip
                    peer_id = f"{peer_ip}:{peer_tcp_port}" if peer_tcp_port else peer_ip
                    if "on_message_received" in self.callbacks:
                        self.callbacks["on_message_received"](peer_id, sender_label, text, sock)

                # 3. Bản tin Truyền File: FILE|<filename>|<size_in_bytes>|<raw file bytes>
                elif frame_type == "FILE":
                    is_file_only_channel = True
                    raw_filename = recv_until_pipe(sock)
                    size_str = recv_until_pipe(sock)
                    total_size = int(size_str)

                    sender_label = peer_name or peer_ip
                    self._receive_file_payload(sock, sender_label, raw_filename, total_size)

                # 4. Bản tin Rời cuộc trò chuyện: BYE|
                elif frame_type == "BYE":
                    peer_id = f"{peer_ip}:{peer_tcp_port}" if peer_tcp_port else peer_ip
                    if "on_peer_bye_tcp" in self.callbacks:
                        self.callbacks["on_peer_bye_tcp"](peer_id, peer_name or peer_ip)
                    break

                else:
                    raise ValueError(f"Unknown frame type: {frame_type}")

        except (ConnectionError, OSError, ValueError):
            # Nếu đứt kết nối trên kênh Chat chính (không phải kênh phụ chỉ gửi file)
            if not is_file_only_channel and peer_name:
                peer_id = f"{peer_ip}:{peer_tcp_port}" if peer_tcp_port else peer_ip
                if "on_peer_disconnected" in self.callbacks:
                    self.callbacks["on_peer_disconnected"](peer_id, peer_name)
        finally:
            try:
                sock.close()
            except Exception:
                pass

    def _receive_file_payload(self, sock: socket.socket, sender_name: str, filename: str, total_size: int):
        """
        Đọc chính xác `total_size` bytes của file theo từng cục 64KB và lưu vào thư mục downloads/.
        Nếu mạng bị đứt giữa chừng -> xóa ngay file bị lỗi (đúng yêu cầu Mục 5.3 đề bài).
        """
        download_dir = ensure_download_dir()
        safe_name = os.path.basename(filename).replace("|", "_") or "received_file"
        final_path = os.path.join(download_dir, safe_name)

        # Nếu trùng tên file có sẵn trong downloads/, thêm số (1), (2)... để không mất file cũ
        base, ext = os.path.splitext(safe_name)
        counter = 1
        while os.path.exists(final_path):
            final_path = os.path.join(download_dir, f"{base}_{counter}{ext}")
            counter += 1

        temp_path = final_path + ".part"  # Lưu tạm vào đuôi .part trong lúc đang tải
        received = 0
        last_reported_pct = -1

        try:
            with open(temp_path, "wb") as f:
                while received < total_size:
                    to_read = min(CHUNK_SIZE, total_size - received)
                    chunk = recv_exact(sock, to_read)
                    f.write(chunk)
                    received += len(chunk)

                    pct = 100 if total_size == 0 else int(received * 100 / total_size)
                    if pct != last_reported_pct and (pct % 10 == 0 or pct == 100):
                        last_reported_pct = pct
                        if "on_file_progress" in self.callbacks:
                            self.callbacks["on_file_progress"](
                                "Receiving", os.path.basename(final_path), total_size, pct, False
                            )

            # Tải đủ 100% byte -> Đổi tên từ .part sang tên file chính thức
            os.replace(temp_path, final_path)
            if "on_file_complete" in self.callbacks:
                self.callbacks["on_file_complete"](sender_name, final_path, total_size)

        except Exception as err:
            # MỤC 5.3 ERROR HANDLING: "transfer interrupted: show an error and delete the partial file."
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            if "on_file_error" in self.callbacks:
                self.callbacks["on_file_error"](
                    f"File transfer of '{safe_name}' from {sender_name} interrupted ({err}). Partial file deleted."
                )


# ==============================================================================
# PHẦN CHẠY THỬ ĐỘC LẬP DÀNH RIÊNG CHO THÀNH VIÊN A (TEST TRỰC TIẾP TRÊN VS CODE)
# ==============================================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test độc lập Module Mạng của Thành viên A")
    parser.add_argument("--name", default="TestA", help="Tên của bạn")
    parser.add_argument("--port", type=int, default=5001, help="Cổng TCP lắng nghe")
    args = parser.parse_args()

    print(f"=== [CHẾ ĐỘ TEST CỦA THÀNH VIÊN A] Tên: {args.name} | Cổng TCP: {args.port} ===")
    print("Mở thêm 1 Terminal nữa chạy với --name Minh --port 5002 để thấy 2 bên tự tìm thấy nhau!")

    def demo_on_hello(name, ip, port, status):
        print(f"  [UDP Nhận] Phát hiện bạn: {name} tại {ip}:{port} (Trạng thái: {status})")

    def demo_on_msg(peer_id, sender, text, sock):
        print(f"  [TCP Nhận Tin Nhắn] Từ [{sender}]: {text}")

    engine = NetworkEngine(
        my_name=args.name,
        my_tcp_port=args.port,
        callbacks={
            "on_peer_hello": demo_on_hello,
            "on_message_received": demo_on_msg,
        },
    )
    engine.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng NetworkEngine...")
        engine.stop()
