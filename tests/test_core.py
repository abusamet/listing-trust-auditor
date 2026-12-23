import unittest
from listing_trust_auditor.core import audit_listing, audit_rows, read_csv, render_text, report_csv, rewrite_skeleton

GOOD=("Price 1250 taka. Delivery charge inside Dhaka 70, outside Dhaka 130 taka. "
 "Delivery time 2-3 days, all over Bangladesh. Cash on Delivery. Size M, L, XL. "
 "Colour navy. Exchange within 3 days. In stock. To order inbox your name, "
 "address and mobile number. WhatsApp 01700000000")

class T(unittest.TestCase):
    def test_good_ready(self):
        a=audit_listing("1","Panjabi",GOOD); self.assertEqual(a.verdict,"READY"); self.assertGreaterEqual(a.score,80)
    def test_hidden_price(self):
        a=audit_listing("2","Dress","dam jante inbox korun, inbox for price"); self.assertIn("hidden_price",a.flags); self.assertIn("price",a.missing)
    def test_hidden_penalty(self):
        a=audit_listing("2","Dress","inbox for price"); b=audit_listing("2","Dress","hello there friend"); self.assertLess(a.score,b.score+1)
    def test_bangla_digits_price(self):
        a=audit_listing("3","শাড়ি","দাম ১৮৫০ টাকা, ক্যাশ অন ডেলিভারি, সারাদেশে"); self.assertIn("price",a.present); self.assertIn("payment",a.present)
    def test_taka_symbol(self):
        self.assertIn("price",audit_listing("4","X","Only ৳999 today, order now please hurry up").present)
    def test_offer_without_deadline(self):
        a=audit_listing("5","X","Big offer 50% off, price 500 taka, delivery charge 60 taka, COD"); self.assertIn("offer_without_deadline",a.flags)
    def test_offer_with_deadline(self):
        a=audit_listing("5","X","Offer until 30 Dec, price 500 taka, delivery charge 60 taka, COD available now"); self.assertNotIn("offer_without_deadline",a.flags)
    def test_exaggerated(self):
        a=audit_listing("6","Cream","100% guarantee miracle cream, price 700 taka, COD, delivery charge 60 taka"); self.assertIn("exaggerated_claim",a.flags)
    def test_missing_fix_lines_bn(self):
        a=audit_listing("7","X","nice product"); self.assertTrue(a.fix_lines_bn); self.assertTrue(a.fix_lines_en)
    def test_grade_bounds(self):
        self.assertEqual(audit_listing("8","X",GOOD).grade,"A"); self.assertEqual(audit_listing("8","X","hi").grade,"F")
    def test_short_post_flag(self):
        self.assertIn("post_too_short",audit_listing("9","X","hi").flags)
    def test_rows_summary(self):
        r=audit_rows([{"id":"1","title":"A","post_text":GOOD},{"id":"2","title":"B","post_text":"inbox for price"}])
        self.assertEqual(r.hidden_price_count,1); self.assertEqual(len(r.audits),2); self.assertIn("price",r.missing_counts)
    def test_csv_roundtrip(self):
        rows=read_csv("id,title,post_text\n1,A,price 100 taka COD delivery charge 60 taka\n"); self.assertEqual(rows[0]["id"],"1")
    def test_report_csv(self):
        r=audit_rows([{"id":"1","title":"A","post_text":GOOD}]); self.assertIn("READY",report_csv(r))
    def test_render_bn(self):
        r=audit_rows([{"id":"1","title":"A","post_text":"inbox for price"}]); self.assertIn("লিস্টিং",render_text(r,"bn"))
    def test_rewrite_skeleton_no_invented_price(self):
        s=rewrite_skeleton(audit_listing("1","Panjabi","inbox for price")); self.assertIn("Price: ___",s)
    def test_contact_phone(self):
        self.assertIn("contact",audit_listing("1","X","price 100 taka call 01712345678 for order details please").present)
    def test_empty_rows(self):
        r=audit_rows([]); self.assertEqual(r.average_score,0.0)
if __name__=="__main__": unittest.main()
