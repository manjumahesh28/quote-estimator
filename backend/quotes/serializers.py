from django.db import transaction
from rest_framework import serializers

from .models import BuildingType, Estimate, PastQuotation, QualityTier, QuotationItem


class QuotationItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuotationItem
        fields = ["id", "sort_order", "category", "item", "description",
                  "unit", "quantity", "rate", "amount"]
        read_only_fields = ["id"]
        extra_kwargs = {"sort_order": {"required": False}}


class PastQuotationSerializer(serializers.ModelSerializer):
    items = QuotationItemSerializer(many=True, required=False)

    class Meta:
        model = PastQuotation
        fields = ["id", "reference", "project_name", "client", "building_type", "location",
                  "area_sqm", "floors", "quality_tier", "quote_year", "total_cost",
                  "notes", "items"]

    def _write_items(self, quotation, items):
        quotation.items.all().delete()
        QuotationItem.objects.bulk_create([
            QuotationItem(quotation=quotation, **{**item, "sort_order": item.get("sort_order", n)})
            for n, item in enumerate(items)
        ])

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items", None)
        quotation = super().create(validated_data)
        if items is not None:
            self._write_items(quotation, items)
        return quotation

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        quotation = super().update(instance, validated_data)
        if items is not None:
            self._write_items(quotation, items)
        return quotation


class EstimateInputSerializer(serializers.Serializer):
    project_name = serializers.CharField(max_length=200)
    building_type = serializers.ChoiceField(choices=BuildingType.choices)
    location = serializers.CharField(max_length=100)
    area_sqm = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=1)
    floors = serializers.IntegerField(min_value=1, max_value=200, default=1)
    quality_tier = serializers.ChoiceField(choices=QualityTier.choices)
    k = serializers.IntegerField(min_value=1, max_value=10, required=False, default=None)
    save = serializers.BooleanField(default=False)


class EstimateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Estimate
        fields = ["id", "project_name", "building_type", "location", "area_sqm", "floors",
                  "quality_tier", "estimated_cost", "total_with_vat", "confidence",
                  "input", "result", "created_at"]
        read_only_fields = fields
