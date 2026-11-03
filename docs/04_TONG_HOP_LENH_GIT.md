** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 🧰 TÀI LIỆU 04: TỔNG HỢP TẤT CẢ CÁC LỆNH GIT SẼ DÙNG TRONG DỰ ÁN
*(Bảng tra cứu nhanh - Cheat Sheet dành cho cả 3 thành viên)*

---

## 1. NHÓM LỆNH DÙNG HÀNG NGÀY (90% THỜI GIAN CHỈ DÙNG 5 LỆNH NÀY)

| Câu lệnh | Ý nghĩa dễ hiểu | Khi nào dùng? |
| :--- | :--- | :--- |
| `git status` | Xem trạng thái hiện tại: những file nào đang bị sửa đổi, file nào đã gom vào giỏ chờ lưu. | Dùng bất kỳ lúc nào muốn kiểm tra xem mình đã sửa những file gì. |
| `git pull` | Kéo code mới nhất từ trên GitHub về máy tính của mình. | **Bắt buộc gõ đầu tiên** mỗi khi mở máy lên chuẩn bị code, và trước khi `git push`. |
| `git add <tên_file>` | Đưa file vừa sửa vào "giỏ hàng" chuẩn bị đóng gói (Ví dụ: `git add member_a_network.py`). | Khi đã sửa và chạy thử xong file của mình. *(Hoặc dùng `git add .` nếu muốn gom tất cả các file).* |
| `git commit -m "Nội dung"` | Đóng gói các file trong giỏ hàng kèm theo lời ghi chú lịch sử. | Ngay sau khi chạy `git add`. |
| `git push` | Đẩy gói commit vừa đóng lên kho chứa GitHub trên mạng. | Ngay sau khi chạy `git commit`. |

---

## 2. NHÓM LỆNH KIỂM TRA LỊCH SỬ & SO SÁNH CODE

| Câu lệnh | Ý nghĩa dễ hiểu |
| :--- | :--- |
| `git log -n 5` | Xem 5 lần lưu code (commit) gần đây nhất của cả nhóm (biết ai vừa đẩy code lúc mấy giờ, nội dung là gì). |
| `git log --oneline` | Xem toàn bộ lịch sử dự án dạng rút gọn (mỗi lần commit chỉ hiện trên 1 dòng gọn gàng). |
| `git diff` | Xem chi tiết từng dòng code mình vừa thêm (`+` màu xanh) hoặc vừa xóa (`-` màu đỏ) so với bản gốc trước khi `git add`. |
| `git remote -v` | Kiểm tra xem thư mục hiện tại đang kết nối với đường link GitHub nào. |

---

## 3. NHÓM LỆNH "CỨU HỘ" KHI GẶP SỰ CỐ (CỰC KỲ HỮU ÍCH!)

### Tình huống 1: Lỡ tay sửa nhầm hoặc xóa mất code trong file của bạn khác (chưa `commit`), muốn khôi phục lại như cũ!
Ví dụ bạn là A nhưng lỡ tay gõ nhầm vào file `member_c_gui.py` của bạn C. Để trả file của C về nguyên trạng ban đầu:
```powershell
git checkout -- member_c_gui.py
```
*(Hoặc lệnh mới tương đương: `git restore member_c_gui.py`).*

### Tình huống 2: Đang sửa dở file trên máy mà gõ `git pull` bị báo lỗi không cho kéo về!
Khi bạn đang sửa dở code mà muốn kéo code mới trên GitHub về, hãy dùng "túi cất tạm" (`stash`) theo 3 dòng sau:
```powershell
git stash          # 1. Cất tạm các dòng đang sửa dở vào ngăn kéo
git pull           # 2. Kéo code mới nhất trên GitHub về máy
git stash pop      # 3. Lấy lại các dòng đang sửa dở ra làm tiếp!
```

### Tình huống 3: Đã `git add` nhầm một file không muốn đẩy lên, muốn bỏ nó ra khỏi giỏ hàng
```powershell
git reset HEAD <tên_file>
```
*(Code bạn viết trong file đó vẫn còn nguyên, chỉ là rút nó ra khỏi giỏ chờ commit).*

### Tình huống 4: Vừa `git commit` xong nhưng phát hiện gõ sai nội dung ghi chú hoặc thiếu sót (chưa `git push`)
* Sửa lại câu ghi chú của lần commit vừa rồi:
  ```powershell
  git commit --amend -m "Noi dung ghi chu moi chinh xac hon"
  ```
* Hoặc hủy lần commit vừa rồi để quay lại trạng thái trước khi commit (code vừa viết vẫn giữ nguyên 100%):
  ```powershell
  git reset --soft HEAD~1
  ```

### Tình huống 5: Gõ `git push` nhưng bị từ chối với thông báo `[rejected] main -> main (fetch first)`
* **Nguyên nhân:** Trong lúc bạn đang ngồi code, một bạn khác trong nhóm vừa đẩy code mới lên GitHub trước bạn vài phút.
* **Cách giải quyết (Chỉ cần 2 lệnh):**
  ```powershell
  git pull
  git push
  ```

---

## 4. NHÓM LỆNH LÀM VIỆC VỚI NHÁNH (BRANCH) — TÙY CHỌN NÂNG CAO

Nếu nhóm muốn thử nghiệm một tính năng lớn mà sợ làm hỏng nhánh chính `main`, bạn có thể tạo một nhánh nháp riêng:

```powershell
# 1. Tạo và chuyển sang nhánh nháp mới tên là "thu-nghiem-gui"
git checkout -b thu-nghiem-gui

# 2. Xem danh sách các nhánh đang có (nhánh hiện tại có dấu *)
git branch

# 3. Quay trở về nhánh chính "main"
git checkout main

# 4. Gộp code từ nhánh "thu-nghiem-gui" vào nhánh "main"
git merge thu-nghiem-gui
```
