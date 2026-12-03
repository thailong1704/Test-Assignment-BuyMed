# Bài thực hành B01

Ngôn ngữ: Python 3 (đã chạy với Python 3.13), chỉ dùng thư viện chuẩn, không cần cài thêm gì.

## Cấu trúc

```
bai1/
  bai1.py              chương trình làm sạch dữ liệu
  orders.csv, report.txt   dữ liệu đề cho
  clean.csv, excluded.csv, summary.json   KẾT QUẢ NỘP
bai2_bai3/
  checkout_v1.py       Bài 2 (v1)
  checkout_v2.py       Bài 3 (v2, thêm eligible)
  test_v1.py, test_v2.py   kiểm thử
  sample_v1.json, sample_v2.json   đầu vào mẫu của đề
  output_v1.json, output_v2.json   kết quả chạy thực tế trên mẫu
  ket_qua_test.txt     kết quả chạy test thực tế
  v1_to_v2.diff        phần code thay đổi từ v1 sang v2
```

## Cách chạy

```bash
# Bài 1
cd bai1
python bai1.py orders.csv .          # tạo clean.csv, excluded.csv, summary.json

# Bài 2 và Bài 3
cd ../bai2_bai3
python checkout_v1.py sample_v1.json   # hoặc: python checkout_v1.py < sample_v1.json
python checkout_v2.py sample_v2.json   # hoặc: python checkout_v2.py < sample_v2.json
python -m unittest -v test_v1 test_v2
```

Kết quả thực tế: Bài 2 và Bài 3 có 43/43 test đạt (xem `bai2_bai3/ket_qua_test.txt`). Bài 1 tự kiểm tra bằng `assert` mỗi lần chạy (xem mục "Cách đối chiếu").

---

## Bài 1: Kết quả và phân tích

**Kết quả:** 50 dòng dữ liệu, trong đó **20 đơn hợp lệ** và **30 dòng bị loại** (22 STATUS, 5 DUPLICATE, 1 MISSING_AMOUNT, 1 NEGATIVE_AMOUNT, 1 CURRENCY). Doanh thu đúng là **10,146,100 VND**.

**Cách làm:** đọc từng dòng theo thứ tự. Mỗi dòng được kiểm tra lần lượt: trùng → trạng thái → thiếu tiền → số âm → tiền tệ, và dừng ở lỗi đầu tiên, nên lý do ghi lại luôn là lý do có ưu tiên cao nhất. Lần xuất hiện đầu tiên của một order_id luôn được giữ để xét tiếp (kể cả khi sau đó nó bị loại vì lý do khác), các lần sau là DUPLICATE. Đơn USD được nhân với 24,100 bằng số nguyên.

### Sai sót trong report.txt
Con số 22,120,142 VND của báo cáo đúng bằng tổng cột `amount` cộng thẳng trên cả 50 dòng, không lọc gì. Cụ thể báo cáo đã:
1. Cộng cả 5 dòng trùng (O012, O030, O001, O006, O002).
2. Cộng cả đơn PENDING, CANCELLED, REFUNDED. Đơn đã hoàn tiền không phải doanh thu.
3. Cộng cả số âm (O018, −100).
4. Cộng 200 EUR như 200 VND, trong khi EUR không được hỗ trợ.
5. Cộng 21 USD như 21 VND, đúng ra là 506,100 VND. Lỗi này làm đổi cả khách đứng đầu: nếu không quy đổi thì C02 sẽ đứng đầu thay vì C07.
6. Ghi "số dòng = 50": đây là số dòng thô, không phải số đơn hợp lệ (20).
7. Kết luận "doanh thu cao nhất = lợi nhuận cao nhất, dồn toàn bộ ngân sách" không có cơ sở (xem bên dưới).

### Khách hàng có doanh thu cao nhất
**C07: 2,086,100 VND** (O013 820,000 + O006 21 USD = 506,100 + O020 760,000). Tiếp theo là C02 với 1,940,000 và C01 với 1,780,000. Khoảng cách giữa C07 và C02 nhỏ, và một phần đáng kể doanh thu của C07 đến từ một đơn USD duy nhất.

### Có xác định được lợi nhuận và phân bổ ngân sách không?
**Không.** Dữ liệu chỉ có doanh thu, không có giá vốn, phí vận chuyển, chi phí hoàn hàng hay chi phí marketing, nên không tính được lợi nhuận. Phân bổ ngân sách ưu đãi cần biết ưu đãi có làm tăng doanh thu hoặc lợi nhuận hay không. Dồn toàn bộ ngân sách cho một khách cũng tạo rủi ro tập trung.

### Dữ liệu cần thêm
Giá vốn từng đơn hoặc sản phẩm, phí vận chuyển, chi phí hoàn tiền, chi phí ưu đãi và marketing theo khách hoặc kênh, ngày đặt hàng (để xét xu hướng và tần suất mua), lịch sử phản hồi với các đợt ưu đãi trước, và tỷ giá theo ngày giao dịch nếu cần chính xác hơn tỷ giá cố định.

### Cách đối chiếu
- Số đơn hợp lệ + số dòng bị loại = 50 dòng (chương trình tự kiểm tra bằng `assert`).
- Tổng doanh thu theo khách = tổng doanh thu chung; `clean.csv` không còn order_id trùng.
- Tính lại độc lập bằng pandas (cách viết khác hẳn) cho ra cùng 20 đơn, cùng 10,146,100, cùng doanh thu từng khách.
- Kiểm tra tay các dòng đặc biệt: O012 (dòng 4 thiếu tiền, dòng 18 trùng), O030 (0 đồng vẫn hợp lệ), O006 (21 × 24,100 = 506,100).
- Tái tạo được đúng con số sai của báo cáo (22,120,142), xác nhận báo cáo không lọc gì.

---

## Bài 2: v1

Thứ tự tính trong `calculate()`, dùng toàn bộ phép tính số nguyên (`x * 9 // 100`) để tránh sai số số thực:
1. Giảm tự động: chỉ khi subtotal > 420,000; giảm `subtotal * 9 // 100`, tối đa 70,000.
2. Phí ship bằng 0 nếu subtotal ≥ 930,000 (so với subtotal trước giảm).
3. Voucher: chỉ khi voucher=true và cơ sở tính ≥ 665,000. Voucher = `min(68,000, floor(16% cơ sở) − giảm tự động)`, nên giảm tự động luôn được ưu tiên.
4. Tổng = subtotal − giảm tự động − voucher + ship.

Kiểm tra đầu vào dùng `type(x) is int`, vì trong Python `True` là lớp con của `int` và `100.0` là số thực, cả hai đều phải bị loại. Mỗi phần tử được xử lý độc lập, nên phần tử sai chỉ trả về `{id, error}` và không làm dừng cả mảng.

**Kiểm thử (25 bài):** giá trị biên tại mỗi ngưỡng và lệch 1 đồng (420,000/420,001; 777,777/777,778; 929,999/930,000; 664,999/665,000; 862,499/862,500), các kiểu dữ liệu sai, trường dư, mảng có phần tử sai ở giữa, 20,000 đơn ngẫu nhiên kiểm tra các bất biến, và chạy qua dòng lệnh bằng file và stdin.

## Bài 3: v2 (thêm eligible)

`eligible` là phần giá trị hàng được áp dụng ưu đãi. Thay đổi so với v1 (xem `v1_to_v2.diff`):
- `base = subtotal` đổi thành `base = eligible`, nên ngưỡng và mức giảm tự động, ngưỡng voucher và trần 16% đều tính trên eligible.
- Thêm kiểm tra: eligible bắt buộc có, là số nguyên (không nhận boolean hay số thập phân), và 0 ≤ eligible ≤ subtotal.
- Không đổi: miễn phí ship và tổng thanh toán vẫn dựa trên subtotal đầy đủ.

**Kiểm thử thêm (18 bài):** từng quy tắc với eligible khác subtotal, ship không phụ thuộc eligible, eligible sai kiểu, lớn hơn subtotal hoặc bị thiếu. **Kiểm tra hồi quy** gọi trực tiếp code v1 để so sánh: với eligible = subtotal, v2 cho kết quả giống hệt v1 trên 26 trường hợp biên, 50,000 đơn ngẫu nhiên và toàn bộ `sample_v1.json`.

---

## Giả định và giới hạn

**Bài 1**
- Tên cột lấy theo `orders.csv`: order_id, customer_id, status, amount, currency.
- `status` và `currency` được bỏ khoảng trắng và không phân biệt hoa thường (dữ liệu thật không có trường hợp này nên kết quả không bị ảnh hưởng).
- Số tiền không phải số nguyên (ví dụ `12.5`, `abc`) được xếp vào MISSING_AMOUNT, vì đề không có mã lý do riêng (dữ liệu thật không có trường hợp này).
- Số dòng tính theo bản ghi CSV (header là dòng 1); giả định không có ô chứa xuống dòng.

**Bài 2 và Bài 3**
- Phần tử không phải object, hoặc `id` không phải chuỗi, trả về `INVALID_INPUT` với `id` giữ nguyên (hoặc `null`).
- Không kiểm tra id trùng; giả định bên gọi đảm bảo id là duy nhất.
- Nếu toàn bộ đầu vào không phải mảng JSON thì chương trình báo lỗi và thoát với mã khác 0.
- v2: thiếu `eligible` thì trả về `INVALID_INPUT`, không tự gán bằng subtotal (vì đề ghi "bắt buộc" và không được tự điền dữ liệu).

## Sử dụng AI

Tôi sử dụng Claude (Anthropic) trong quá trình làm bài:
- Phân tích đề và chỉ ra các điểm dễ sai (thứ tự ưu tiên lý do loại, không bỏ đơn 0 đồng, `True` là kiểu `int` trong Python, làm tròn xuống bằng phép chia nguyên).
- Viết mã nguồn cho cả 3 bài và các bộ kiểm thử.

Cách tôi kiểm tra lại kết quả do AI tạo ra:
- Đọc lại code, đối chiếu từng bước trong hàm `calculate()` với từng quy tắc của đề.
- Tính tay một số trường hợp để so với kết quả chương trình, ví dụ đơn 700,000 có voucher cho tổng 618,000, và 21 USD quy đổi thành 506,100 VND.
- Tự chạy chương trình và toàn bộ bộ kiểm thử trên máy của mình (kết quả trong `bai2_bai3/ket_qua_test.txt`).

