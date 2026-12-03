"""Bài 1 - Làm sạch orders.csv và tạo clean.csv, excluded.csv, summary.json.

Cách chạy:
    python bai1.py orders.csv            # ghi kết quả vào thư mục hiện tại
    python bai1.py orders.csv out/       # ghi vào thư mục out/
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

# ---- Cấu hình (sửa lại nếu tên cột trong orders.csv khác) ----
COL_ORDER = "order_id"
COL_CUSTOMER = "customer_id"
COL_STATUS = "status"
COL_AMOUNT = "amount"
COL_CURRENCY = "currency"

RATE_TO_VND = {"VND": 1, "USD": 24_100}   # chỉ hỗ trợ 2 loại tiền này
INT_RE = re.compile(r"^-?\d+$")            # số nguyên, cho phép dấu trừ


def norm(value):
    """Bỏ khoảng trắng thừa; None -> chuỗi rỗng."""
    return (value or "").strip()


def classify(row, seen_ids):
    """Trả về (reason, None) nếu loại, hoặc (None, revenue_vnd) nếu hợp lệ.

    Thứ tự kiểm tra = thứ tự ưu tiên lý do trong đề:
    DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY
    """
    order_id = norm(row.get(COL_ORDER))

    # 1. Trùng: lần xuất hiện đầu tiên luôn được "giữ" (kể cả khi sau đó nó
    #    bị loại vì lý do khác); các lần sau đều là DUPLICATE.
    if order_id in seen_ids:
        return "DUPLICATE", None
    seen_ids.add(order_id)

    # 2. Trạng thái: chỉ COMPLETED
    if norm(row.get(COL_STATUS)).upper() != "COMPLETED":
        return "STATUS", None

    # 3. Thiếu số tiền (ô trống). Không tự điền.
    raw_amount = norm(row.get(COL_AMOUNT))
    if raw_amount == "":
        return "MISSING_AMOUNT", None
    if not INT_RE.match(raw_amount):
        # Giả định: không phải số nguyên (vd "12.5", "abc") -> coi như không
        # có số tiền hợp lệ. Đề không có mã lý do riêng cho trường hợp này.
        return "MISSING_AMOUNT", None

    # 4. Số âm. Lưu ý: 0 là hợp lệ, không được bỏ qua.
    amount = int(raw_amount)
    if amount < 0:
        return "NEGATIVE_AMOUNT", None

    # 5. Tiền tệ
    currency = norm(row.get(COL_CURRENCY)).upper()
    if currency not in RATE_TO_VND:
        return "CURRENCY", None

    return None, amount * RATE_TO_VND[currency]


def profile(rows):
    """In thống kê nhanh để nhìn dữ liệu thật trước khi tin vào quy tắc."""
    print("== Khám phá dữ liệu ==")
    print("Số dòng dữ liệu:", len(rows))
    print("status  :", dict(Counter(r.get(COL_STATUS) for r in rows)))
    print("currency:", dict(Counter(r.get(COL_CURRENCY) for r in rows)))
    odd = [r.get(COL_AMOUNT) for r in rows
           if not INT_RE.match(norm(r.get(COL_AMOUNT)))]
    print("amount không phải số nguyên:", odd)
    print()


def main(src, out_dir="."):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(src, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    profile(rows)

    seen, clean, excluded = set(), [], []
    for i, row in enumerate(rows):
        line_no = i + 2                        # header là dòng 1
        reason, revenue = classify(row, seen)
        oid = norm(row.get(COL_ORDER))
        if reason:
            excluded.append({"row": line_no, "order_id": oid, "reason": reason})
        else:
            clean.append({"order_id": oid,
                          "customer_id": norm(row.get(COL_CUSTOMER)),
                          "revenue_vnd": revenue})

    by_customer = {}
    for c in clean:
        by_customer[c["customer_id"]] = by_customer.get(c["customer_id"], 0) + c["revenue_vnd"]
    summary = {
        "valid_orders": len(clean),
        "revenue_vnd": sum(c["revenue_vnd"] for c in clean),
        "revenue_by_customer": dict(sorted(by_customer.items())),
    }

    with open(out / "clean.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["order_id", "customer_id", "revenue_vnd"])
        w.writeheader(); w.writerows(clean)
    with open(out / "excluded.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["row", "order_id", "reason"])
        w.writeheader(); w.writerows(excluded)
    with open(out / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # ---- Tự đối chiếu ----
    assert len(clean) + len(excluded) == len(rows), "mất dòng!"
    assert sum(by_customer.values()) == summary["revenue_vnd"]
    assert len({c["order_id"] for c in clean}) == len(clean), "clean còn trùng"

    print("== Kết quả ==")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Lý do loại:", dict(Counter(e["reason"] for e in excluded)))
    top = max(by_customer.items(), key=lambda kv: kv[1], default=None)
    print("Khách doanh thu cao nhất:", top)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Dùng: python bai1.py orders.csv [thư_mục_ra]")
    main(*sys.argv[1:3])
