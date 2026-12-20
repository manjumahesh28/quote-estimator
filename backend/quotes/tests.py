from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from . import engine
from .importer import import_quotations_csv
from .models import PastQuotation


def past(ref, btype="villa", area=650, tier=3, year=2024, total=3_000_000, location="Dubai"):
    items = [
        {"sort_order": 0, "category": "fees", "item": "Design fees", "description": "",
         "unit": "LS", "quantity": None, "rate": None, "amount": total * 0.2},
        {"sort_order": 1, "category": "structure", "item": "Concrete C40", "description": "",
         "unit": "m3", "quantity": area * 0.2, "rate": None, "amount": total * 0.5},
        {"sort_order": 2, "category": "finishes", "item": "Floor tiles", "description": "",
         "unit": "m2", "quantity": area * 0.9, "rate": None, "amount": total * 0.3},
    ]
    return {"reference": ref, "project_name": ref, "building_type": btype, "location": location,
            "area_sqm": area, "floors": 2, "quality_tier": tier, "quote_year": year,
            "total_cost": total, "items": items}


NEW = {"building_type": "villa", "location": "Dubai", "area_sqm": 650.0, "floors": 2,
       "quality_tier": 3}


class EngineTests(TestCase):
    def test_closest_match_ranks_first(self):
        result = engine.estimate(NEW, [past("FAR", btype="office", area=5000, tier=1, year=2019),
                                       past("NEAR", btype="villa", area=600, tier=3, year=2025)],
                                 k=2, year=2026)
        self.assertEqual(result["matches"][0]["reference"], "NEAR")

    def test_boq_follows_firm_order_and_adds_up(self):
        quotes = [past("A"), past("B", area=700, year=2023)]
        result = engine.estimate(NEW, quotes, k=2, year=2026)
        numbers = [c["number"] for c in result["boq"]]
        self.assertEqual(numbers, sorted(numbers))
        self.assertEqual(result["boq"][0]["category"], "fees")
        total = sum(c["subtotal"] for c in result["boq"])
        self.assertAlmostEqual(total, result["estimated_cost"], delta=1.0)

    def test_boq_codes_and_quantities(self):
        result = engine.estimate(NEW, [past("A"), past("B")], k=2, year=2026)
        structure = next(c for c in result["boq"] if c["category"] == "structure")
        self.assertTrue(structure["items"][0]["code"].startswith("4."))
        concrete = next(i for i in structure["items"] if i["item"] == "Concrete C40")
        self.assertAlmostEqual(concrete["quantity"], 650 * 0.2, delta=0.01)

    def test_no_quotations_is_an_error(self):
        with self.assertRaises(ValueError):
            engine.estimate(NEW, [], k=3)


class ImportTests(TestCase):
    CSV = (
        "reference,project_name,building_type,location,area_sqm,floors,quality_tier,"
        "quote_year,category,item,unit,quantity,amount\n"
        "Q1,Test Villa,villa,Dubai,500,2,2,2024,fees,Design,LS,,10000\n"
        "Q1,Test Villa,villa,Dubai,500,2,2,2024,structure,Concrete,m3,100,90000\n"
        "Q2,Bad Villa,castle,Dubai,500,2,2,2024,fees,Design,LS,,10000\n"
    )

    def test_import_creates_and_skips_bad_quotations(self):
        result = import_quotations_csv(SimpleUploadedFile("q.csv", self.CSV.encode()))
        self.assertEqual(result["created"], 1)
        self.assertFalse(PastQuotation.objects.filter(reference="Q2").exists())
        q = PastQuotation.objects.get(reference="Q1")
        self.assertEqual(q.items.count(), 2)
        self.assertEqual(float(q.total_cost), 100000.0)
        self.assertTrue(any("castle" in p for p in result["problems"]))

    def test_reimport_updates_instead_of_duplicating(self):
        import_quotations_csv(SimpleUploadedFile("q.csv", self.CSV.encode()))
        result = import_quotations_csv(SimpleUploadedFile("q.csv", self.CSV.encode()))
        self.assertEqual(result["updated"], 1)
        self.assertEqual(PastQuotation.objects.filter(reference="Q1").count(), 1)


class ApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        import_quotations_csv(SimpleUploadedFile("q.csv", ImportTests.CSV.encode()))

    def test_estimate_endpoint(self):
        resp = self.client.post("/api/estimate/", {
            "project_name": "Al Barsha Villa", "building_type": "villa", "location": "Dubai",
            "area_sqm": 500, "floors": 2, "quality_tier": 2}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("boq", resp.json()["result"])
        self.assertIsNone(resp.json()["estimate_id"])

    def test_estimate_validates_input(self):
        resp = self.client.post("/api/estimate/", {
            "project_name": "x", "building_type": "castle", "location": "Dubai",
            "area_sqm": 500, "quality_tier": 2}, format="json")
        self.assertEqual(resp.status_code, 400)

    def test_quotations_list_and_meta(self):
        resp = self.client.get("/api/quotations/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["count"], 1)
        self.assertEqual(self.client.get("/api/meta/").status_code, 200)

    def test_health(self):
        self.assertEqual(self.client.get("/healthz").json(), {"status": "ok"})
