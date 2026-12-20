from django.db import models


class BuildingType(models.TextChoices):
    VILLA = "villa", "Villa"
    RESIDENTIAL_TOWER = "residential_tower", "Residential tower"
    OFFICE = "office", "Office"
    RETAIL = "retail", "Retail"
    WAREHOUSE = "warehouse", "Warehouse"
    SCHOOL = "school", "School"
    HOSPITAL = "hospital", "Hospital"
    HOTEL = "hotel", "Hotel"
    INTERIOR_FITOUT = "interior_fitout", "Interior fit-out"


class QualityTier(models.IntegerChoices):
    ECONOMY = 1, "Economy"
    STANDARD = 2, "Standard"
    PREMIUM = 3, "Premium"
    LUXURY = 4, "Luxury"


class Category(models.TextChoices):
    FEES = "fees", "Design & Consultancy Fees"
    PRELIMS = "prelims", "Preliminaries"
    SUBSTRUCTURE = "substructure", "Substructure & Foundations"
    STRUCTURE = "structure", "Superstructure"
    ENVELOPE = "envelope", "Facade & Envelope"
    MEP = "mep", "MEP Services"
    FINISHES = "finishes", "Internal Finishes"
    EXTERNAL = "external", "External Works"
    OTHER = "other", "Other"


class PastQuotation(models.Model):
    reference = models.CharField(max_length=40, unique=True)
    project_name = models.CharField(max_length=200)
    client = models.CharField(max_length=200, blank=True)
    building_type = models.CharField(max_length=30, choices=BuildingType.choices)
    location = models.CharField(max_length=100)
    area_sqm = models.DecimalField(max_digits=10, decimal_places=2)
    floors = models.PositiveIntegerField(default=1)
    quality_tier = models.PositiveSmallIntegerField(choices=QualityTier.choices)
    quote_year = models.PositiveIntegerField()
    total_cost = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-quote_year", "reference"]

    def __str__(self):
        return f"{self.reference} - {self.project_name}"


class QuotationItem(models.Model):
    """One line of a past quotation's Bill of Quantities."""
    quotation = models.ForeignKey(PastQuotation, on_delete=models.CASCADE, related_name="items")
    category = models.CharField(max_length=20, choices=Category.choices)
    item = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=300, blank=True)
    unit = models.CharField(max_length=20, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.quotation.reference}: {self.item or self.category}"


class Estimate(models.Model):
    project_name = models.CharField(max_length=200)
    building_type = models.CharField(max_length=30, choices=BuildingType.choices)
    location = models.CharField(max_length=100)
    area_sqm = models.DecimalField(max_digits=10, decimal_places=2)
    floors = models.PositiveIntegerField(default=1)
    quality_tier = models.PositiveSmallIntegerField(choices=QualityTier.choices)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=2)
    total_with_vat = models.DecimalField(max_digits=14, decimal_places=2)
    confidence = models.CharField(max_length=10)
    input = models.JSONField(default=dict)
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.project_name} ({self.estimated_cost})"
