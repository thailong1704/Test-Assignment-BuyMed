"""Kiểm thử tự động cho v1. Chạy: python -m unittest -v test_v1"""
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from checkout_v1 import process, process_item

HERE = Path(__file__).parent


def run(subtotal, shipping=30_000, voucher=False, **extra):
    return process_item({"id": "T", "subtotal": subtotal,
                         "shipping": shipping, "voucher": voucher, **extra})


class TestSample(unittest.TestCase):
    def test_sample_v1(self):
        data = json.loads((HERE / "sample_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(process(data), [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
        ])


class TestAutomaticDiscount(unittest.TestCase):
    def test_at_threshold_no_discount(self):          # điều kiện là "> 420,000"
        self.assertEqual(run(420_000)["automatic_discount"], 0)

    def test_just_above_threshold(self):              # 37,800.09 -> 37,800
        self.assertEqual(run(420_001)["automatic_discount"], 37_800)

    def test_rounds_down(self):                       # 69,999.93 -> 69,999
        self.assertEqual(run(777_777)["automatic_discount"], 69_999)

    def test_capped_at_70000(self):                   # 70,000.02 -> trần 70,000
        self.assertEqual(run(777_778)["automatic_discount"], 70_000)
        self.assertEqual(run(1_000_000_000)["automatic_discount"], 70_000)

    def test_not_applied_on_shipping(self):
        # subtotal 420,000 + ship lớn: vẫn không giảm vì chỉ xét subtotal
        r = run(420_000, shipping=500_000)
        self.assertEqual(r["automatic_discount"], 0)
        self.assertEqual(r["total"], 920_000)


class TestShipping(unittest.TestCase):
    def test_below_free_ship(self):
        self.assertEqual(run(929_999)["shipping"], 30_000)

    def test_free_ship_at_threshold(self):
        self.assertEqual(run(930_000)["shipping"], 0)

    def test_free_ship_uses_subtotal_before_discount(self):
        # 930,000 - 70,000 = 860,000 < 930,000 nhưng vẫn được miễn phí
        r = run(930_000, voucher=True)
        self.assertEqual(r["shipping"], 0)


class TestVoucher(unittest.TestCase):
    def test_voucher_false(self):
        self.assertEqual(run(900_000, voucher=False)["voucher_discount"], 0)

    def test_below_voucher_threshold(self):
        self.assertEqual(run(664_999, voucher=True)["voucher_discount"], 0)

    def test_at_threshold_cut_by_cap(self):
        # trần 16% = 106,400; tự động 59,850 -> voucher còn 46,550
        r = run(665_000, voucher=True)
        self.assertEqual((r["automatic_discount"], r["voucher_discount"]), (59_850, 46_550))
        self.assertEqual(r["total"], 665_000 - 59_850 - 46_550 + 30_000)

    def test_cap_just_below_full_voucher(self):
        # trần floor(137,999.84) = 137,999 -> voucher 67,999
        self.assertEqual(run(862_499, voucher=True)["voucher_discount"], 67_999)

    def test_full_voucher(self):
        # trần 138,000 - 70,000 = 68,000 -> đủ 68,000
        self.assertEqual(run(862_500, voucher=True)["voucher_discount"], 68_000)

    def test_big_order(self):
        r = run(1_000_000_000, shipping=1_000_000_000, voucher=True)
        self.assertEqual(r, {"id": "T", "automatic_discount": 70_000, "voucher_discount": 68_000,
                             "shipping": 0, "total": 1_000_000_000 - 138_000})


class TestValidation(unittest.TestCase):
    BAD_AMOUNTS = [True, False, "100", None, 100.0, 100.5, -1, 1_000_000_001, [], {}]

    def assertInvalid(self, item):
        self.assertEqual(process_item(item), {"id": item.get("id") if isinstance(item, dict) else None,
                                              "error": "INVALID_INPUT"})

    def test_bad_subtotal(self):
        for v in self.BAD_AMOUNTS:
            with self.subTest(v=v):
                self.assertInvalid({"id": "X", "subtotal": v, "shipping": 0, "voucher": False})

    def test_bad_shipping(self):
        for v in self.BAD_AMOUNTS:
            with self.subTest(v=v):
                self.assertInvalid({"id": "X", "subtotal": 0, "shipping": v, "voucher": False})

    def test_bad_voucher(self):
        for v in ["true", 1, 0, None]:
            with self.subTest(v=v):
                self.assertInvalid({"id": "X", "subtotal": 0, "shipping": 0, "voucher": v})

    def test_missing_fields(self):
        for key in ["subtotal", "shipping", "voucher"]:
            item = {"id": "X", "subtotal": 0, "shipping": 0, "voucher": False}
            del item[key]
            with self.subTest(missing=key):
                self.assertInvalid(item)

    def test_bad_id_and_non_object(self):
        self.assertInvalid({"id": 5, "subtotal": 0, "shipping": 0, "voucher": False})
        self.assertInvalid({"subtotal": 0, "shipping": 0, "voucher": False})
        self.assertEqual(process_item("abc"), {"id": None, "error": "INVALID_INPUT"})

    def test_boundaries_valid(self):
        self.assertNotIn("error", run(0, shipping=0))
        self.assertNotIn("error", run(1_000_000_000, shipping=1_000_000_000))

    def test_extra_fields_ignored(self):
        self.assertNotIn("error", run(100, note="hello", eligible="abc"))

    def test_bad_item_does_not_stop_array(self):
        out = process([
            {"id": "A", "subtotal": 1, "shipping": 0, "voucher": False},
            {"id": "B", "subtotal": "x", "shipping": 0, "voucher": False},
            {"id": "C", "subtotal": 2, "shipping": 0, "voucher": False},
        ])
        self.assertEqual([o["id"] for o in out], ["A", "B", "C"])
        self.assertEqual(out[1], {"id": "B", "error": "INVALID_INPUT"})
        self.assertEqual(out[2]["total"], 2)


class TestInvariants(unittest.TestCase):
    """Kiểm tra ngẫu nhiên 20,000 đơn: các tính chất luôn phải đúng."""

    def test_random(self):
        rng = random.Random(42)
        for _ in range(20_000):
            s = rng.choice([rng.randint(0, 2_000_000), rng.randint(0, 1_000_000_000)])
            ship = rng.randint(0, 100_000)
            v = rng.choice([True, False])
            r = run(s, shipping=ship, voucher=v)
            a, vd = r["automatic_discount"], r["voucher_discount"]
            self.assertTrue(0 <= a <= 70_000)
            self.assertTrue(0 <= vd <= 68_000)
            self.assertLessEqual(a + vd, max(a, s * 16 // 100))
            if not v:
                self.assertEqual(vd, 0)
            self.assertEqual(r["total"], s - a - vd + r["shipping"])
            self.assertGreaterEqual(r["total"], 0)


class TestCLI(unittest.TestCase):
    def test_file_and_stdin_give_same_output(self):
        script, sample = str(HERE / "checkout_v1.py"), str(HERE / "sample_v1.json")
        out_file = subprocess.run([sys.executable, script, sample],
                                  capture_output=True, text=True, check=True).stdout
        out_stdin = subprocess.run([sys.executable, script], input=Path(sample).read_text(),
                                   capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out_file), json.loads(out_stdin))
        self.assertEqual(len(json.loads(out_file)), 3)


if __name__ == "__main__":
    unittest.main()
