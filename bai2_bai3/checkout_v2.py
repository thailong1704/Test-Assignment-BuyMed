"""Bài 3 - Tính thanh toán, phiên bản v2 (thêm trường eligible).

Thay đổi so với v1:
  - Đầu vào có thêm eligible: số nguyên, 0 <= eligible <= subtotal.
  - Ngưỡng/mức giảm tự động, ngưỡng voucher và trần 16% dùng eligible.
  - Miễn phí giao hàng và tổng thanh toán vẫn dùng subtotal đầy đủ.

Cách chạy:
    python checkout_v2.py sample_v2.json      # đọc từ file
    python checkout_v2.py < sample_v2.json    # đọc từ stdin
Kết quả: một mảng JSON in ra stdout.
"""
import json
import sys

MAX_AMOUNT = 1_000_000_000

AUTO_THRESHOLD = 420_000      # eligible > ngưỡng này mới được giảm tự động
AUTO_PERCENT = 9
AUTO_MAX = 70_000
FREE_SHIP_THRESHOLD = 930_000  # subtotal >= ngưỡng này thì miễn phí giao hàng
VOUCHER_THRESHOLD = 665_000    # cơ sở tính >= ngưỡng này mới dùng được voucher
VOUCHER_MAX = 68_000
COMBINED_CAP_PERCENT = 16      # tổng 2 khoản giảm <= 16% cơ sở tính

INVALID = "INVALID_INPUT"


def is_valid_amount(value):
    # type(...) is int: loại bool (bool là lớp con của int trong Python),
    # loại float (kể cả 100.0), chuỗi và None.
    return type(value) is int and 0 <= value <= MAX_AMOUNT


def calculate(subtotal, shipping, voucher, eligible):
    """Tính toán thuần tuý; đầu vào đã hợp lệ. Mọi phép tính dùng số nguyên."""
    base = eligible  # v2: cơ sở tính ưu đãi là eligible (v1 là subtotal)

    # 1. Giảm tự động: 9% làm tròn xuống, tối đa 70,000
    automatic = 0
    if base > AUTO_THRESHOLD:
        automatic = min(base * AUTO_PERCENT // 100, AUTO_MAX)

    # 2. Miễn phí giao hàng: dựa trên subtotal TRƯỚC giảm
    final_shipping = 0 if subtotal >= FREE_SHIP_THRESHOLD else shipping

    # 3. Voucher: phần còn lại dưới trần 16%, giảm tự động được ưu tiên
    voucher_discount = 0
    if voucher and base >= VOUCHER_THRESHOLD:
        combined_cap = base * COMBINED_CAP_PERCENT // 100
        voucher_discount = max(0, min(VOUCHER_MAX, combined_cap - automatic))

    total = subtotal - automatic - voucher_discount + final_shipping
    return {
        "automatic_discount": automatic,
        "voucher_discount": voucher_discount,
        "shipping": final_shipping,
        "total": total,
    }


def process_item(item):
    """Xử lý 1 phần tử. Không bao giờ ném lỗi ra ngoài."""
    if not isinstance(item, dict):
        return {"id": None, "error": INVALID}
    item_id = item.get("id")
    if (not isinstance(item_id, str)
            or not is_valid_amount(item.get("subtotal"))
            or not is_valid_amount(item.get("shipping"))
            or type(item.get("voucher")) is not bool):
        return {"id": item_id, "error": INVALID}
    eligible = item.get("eligible")
    if type(eligible) is not int or not 0 <= eligible <= item["subtotal"]:
        return {"id": item_id, "error": INVALID}
    result = calculate(item["subtotal"], item["shipping"], item["voucher"], eligible)
    return {"id": item_id, **result}


def process(items):
    return [process_item(x) for x in items]


def main(argv):
    if len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)
    if not isinstance(data, list):
        sys.exit("Lỗi: đầu vào phải là một mảng JSON")
    print(json.dumps(process(data), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv)
