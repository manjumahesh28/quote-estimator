from django.contrib import admin

from .models import Estimate, PastQuotation, QuotationItem


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0
    fields = ("sort_order", "category", "item", "description", "unit", "quantity", "rate", "amount")


@admin.register(PastQuotation)
class PastQuotationAdmin(admin.ModelAdmin):
    list_display = ("reference", "project_name", "building_type", "location",
                    "area_sqm", "quality_tier", "quote_year", "total_cost")
    list_filter = ("building_type", "quality_tier", "quote_year", "location")
    search_fields = ("reference", "project_name", "client", "location")
    inlines = [QuotationItemInline]


@admin.register(Estimate)
class EstimateAdmin(admin.ModelAdmin):
    list_display = ("project_name", "building_type", "location", "estimated_cost",
                    "confidence", "created_at")
    list_filter = ("confidence", "building_type")
    readonly_fields = ("created_at",)
