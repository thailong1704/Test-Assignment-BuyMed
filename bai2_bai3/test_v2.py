"""Kiểm thử tự động cho v2. Chạy: python -m unittest -v test_v2"""
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

import checkout_v1
import checkout_v2
from checkout_v2 import process, process_item

HERE = Path(__file__).parent


def run(subtotal, eligible, shipping=30_000, voucher=False):
    return process_item({"id": "T", "subtotal": subtotal, "eligible": eligible,
                         "shipping": shipping, "voucher": voucher})


class TestSample(unittest.TestCase):
    def test_sample_v2(self):
        data = json.loads((HERE / "sample_v2.json").read_text(encoding="utf-8"))
        self.assertEqual(process(data), [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
        ])


class TestEligibleRules(unittest.TestCase):
    def test_auto_discount_uses_eligible(self):
        # subtotal lớn nhưng eligible <= 420,000 -> không giảm tự động
        self.assertEqual(run(1_000_000, 420_000)["automatic_discount"], 0)
        # eligible 420,001 -> giảm 9% trên eligible
        self.assertEqual(run(1_000_000, 420_001)["automatic_discount"], 37_800)

    def test_auto_cap_on_eligible(self):
        self.assertEqual(run(2_000_000, 777_777)["automatic_discount"], 69_999)
        self.assertEqual(run(2_000_000, 777_778)["automatic_discount"], 70_000)

    def test_free_ship_still_uses_subtotal(self):
        # eligible nhỏ không làm mất miễn phí ship
        r = run(1_000_000, 0)
        self.assertEqual((r["shipping"], r["total"]), (0, 1_000_000))
        # eligible không ảnh hưởng: subtotal 929,999 vẫn tính ship
        self.assertEqual(run(929_999, 929_999)["shipping"], 30_000)

    def test_voucher_threshold_uses_eligible(self):
        self.assertEqual(run(2_000_000, 664_999, voucher=True)["voucher_discount"], 0)
        r = run(900_000, 665_000, voucher=True)
        # trần 16% của eligible = 106,400; tự động 59,850 -> voucher 46,550
        self.assertEqual((r["automatic_discount"], r["voucher_discount"]), (59_850, 46_550))
        # ship vẫn tính vì subtotal 900,000 < 930,000; tổng dùng subtotal đầy đủ
        self.assertEqual(r["shipping"], 30_000)
        self.assertEqual(r["total"], 900_000 - 59_850 - 46_550 + 30_000)

    def test_combined_cap_uses_eligible(self):
        self.assertEqual(run(2_000_000, 862_499, voucher=True)["voucher_discount"], 67_999)
        r = run(2_000_000, 862_500, voucher=True)
        self.assertEqual(r, {"id": "T", "automatic_discount": 70_000, "voucher_discount": 68_000,
                             "shipping": 0, "total": 2_000_000 - 138_000})

    def test_eligible_zero(self):
        r = run(500_000, 0, voucher=True)
        self.assertEqual((r["automatic_discount"], r["voucher_discount"], r["total"]),
                         (0, 0, 530_000))


class TestEligibleValidation(unittest.TestCase):
    def assertInvalid(self, item):
        self.assertEqual(process_item(item), {"id": item["id"], "error": "INVALID_INPUT"})

    def test_bad_eligible_values(self):
        for v in [True, False, "100", None, 100.0, 1.5, -1, [], {}]:
            with self.subTest(v=v):
                self.assertInvalid({"id": "X", "subtotal": 100, "eligible": v,
                                    "shipping": 0, "voucher": False})

    def test_eligible_greater_than_subtotal(self):
        self.assertInvalid({"id": "X", "subtotal": 100, "eligible": 101,
                            "shipping": 0, "voucher": False})

    def test_eligible_missing(self):
        self.assertInvalid({"id": "X", "subtotal": 100, "shipping": 0, "voucher": False})

    def test_eligible_boundaries_valid(self):
        self.assertNotIn("error", run(100, 0))
        self.assertNotIn("error", run(100, 100))
        self.assertNotIn("error", run(1_000_000_000, 1_000_000_000))

    def test_old_rules_still_validated(self):
        # subtotal sai vẫn lỗi dù eligible hợp lệ
        self.assertInvalid({"id": "X", "subtotal": "100", "eligible": 0,
                            "shipping": 0, "voucher": False})
        self.assertInvalid({"id": "X", "subtotal": 100, "eligible": 0,
                            "shipping": 0, "voucher": "true"})

    def test_bad_item_does_not_stop_array(self):
        out = process([
            {"id": "A", "subtotal": 1, "eligible": 1, "shipping": 0, "voucher": False},
            {"id": "B", "subtotal": 1, "eligible": 2, "shipping": 0, "voucher": False},
            {"id": "C", "subtotal": 2, "eligible": 0, "shipping": 0, "voucher": False},
        ])
        self.assertEqual(out[1], {"id": "B", "error": "INVALID_INPUT"})
        self.assertEqual(out[2]["total"], 2)


class TestRegressionAgainstV1(unittest.TestCase):
    """Khi eligible = subtotal, v2 phải cho kết quả giống hệt v1."""

    BOUNDARIES = [0, 1, 420_000, 420_001, 664_999, 665_000, 777_777, 777_778,
                  862_499, 862_500, 929_999, 930_000, 1_000_000_000]

    def compare(self, subtotal, shipping, voucher):
        base = {"id": "R", "subtotal": subtotal, "shipping": shipping, "voucher": voucher}
        self.assertEqual(checkout_v2.process_item({**base, "eligible": subtotal}),
                         checkout_v1.process_item(base),
                         msg=f"lệch tại {base}")

    def test_boundaries(self):
        for s in self.BOUNDARIES:
            for v in (True, False):
                self.compare(s, 30_000, v)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(50_000):
            s = rng.choice([rng.randint(0, 2_000_000), rng.randint(0, 1_000_000_000)])
            self.compare(s, rng.randint(0, 1_000_000_000), rng.choice([True, False]))

    def test_sample_v1_with_eligible(self):
        data = json.loads((HERE / "sample_v1.json").read_text(encoding="utf-8"))
        with_eligible = [{**x, "eligible": x["subtotal"]} for x in data]
        self.assertEqual(checkout_v2.process(with_eligible), checkout_v1.process(data))


class TestInvariants(unittest.TestCase):
    def test_random(self):
        rng = random.Random(42)
        for _ in range(20_000):
            s = rng.randint(0, 3_000_000)
            e = rng.randint(0, s)
            v = rng.choice([True, False])
            ship = rng.randint(1, 100_000)
            r = run(s, e, shipping=ship, voucher=v)
            a, vd = r["automatic_discount"], r["voucher_discount"]
            self.assertLessEqual(a, min(70_000, e * 9 // 100))
            self.assertLessEqual(a + vd, max(a, e * 16 // 100))   # trần tính trên eligible
            # miễn phí ship chỉ phụ thuộc subtotal, không phụ thuộc eligible
            self.assertEqual(r["shipping"], 0 if s >= 930_000 else ship)
            self.assertEqual(r["total"], s - a - vd + r["shipping"])
            self.assertGreaterEqual(r["total"], 0)


class TestCLI(unittest.TestCase):
    def test_file_and_stdin_give_same_output(self):
        script, sample = str(HERE / "checkout_v2.py"), str(HERE / "sample_v2.json")
        out_file = subprocess.run([sys.executable, script, sample],
                                  capture_output=True, text=True, check=True).stdout
        out_stdin = subprocess.run([sys.executable, script], input=Path(sample).read_text(),
                                   capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out_file), json.loads(out_stdin))


if __name__ == "__main__":
    unittest.main()
