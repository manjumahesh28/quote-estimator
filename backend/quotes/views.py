from django.conf import settings
from django.http import JsonResponse
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from . import engine
from .importer import CSVFormatError, import_quotations_csv
from .models import BuildingType, Estimate, PastQuotation, QualityTier
from .serializers import EstimateInputSerializer, EstimateSerializer, PastQuotationSerializer


class SmallPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 500


def quotation_to_dict(q):
    """Plain data for the engine (no Django objects)."""
    return {
        "reference": q.reference,
        "project_name": q.project_name,
        "client": q.client,
        "building_type": q.building_type,
        "location": q.location,
        "area_sqm": float(q.area_sqm),
        "floors": q.floors,
        "quality_tier": q.quality_tier,
        "quote_year": q.quote_year,
        "total_cost": float(q.total_cost),
        "items": [
            {
                "sort_order": it.sort_order,
                "category": it.category,
                "item": it.item,
                "description": it.description,
                "unit": it.unit,
                "quantity": float(it.quantity) if it.quantity is not None else None,
                "rate": float(it.rate) if it.rate is not None else None,
                "amount": float(it.amount),
            }
            for it in q.items.all()
        ],
    }


def health(request):
    return JsonResponse({"status": "ok"})


class EstimateView(APIView):
    """POST /api/estimate/ - estimate a new project from the closest past quotations."""

    def post(self, request):
        ser = EstimateInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        conf = settings.ESTIMATOR

        new = {
            "building_type": d["building_type"],
            "location": d["location"],
            "area_sqm": float(d["area_sqm"]),
            "floors": d["floors"],
            "quality_tier": int(d["quality_tier"]),
        }
        past = [quotation_to_dict(q) for q in PastQuotation.objects.prefetch_related("items")]
        try:
            result = engine.estimate(
                new, past, k=d["k"] or conf["DEFAULT_K"],
                escalation=conf["ANNUAL_ESCALATION"], vat_rate=conf["VAT_RATE"],
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)

        estimate_id = None
        if d["save"]:
            saved = Estimate.objects.create(
                project_name=d["project_name"], building_type=d["building_type"],
                location=d["location"], area_sqm=d["area_sqm"], floors=d["floors"],
                quality_tier=d["quality_tier"], estimated_cost=result["estimated_cost"],
                total_with_vat=result["total_with_vat"], confidence=result["confidence"],
                input={**new, "project_name": d["project_name"]}, result=result,
            )
            estimate_id = saved.id

        return Response({
            "estimate_id": estimate_id,
            "input": {**new, "project_name": d["project_name"]},
            "result": result,
        })


class MetaView(APIView):
    """GET /api/meta/ - dropdown options and the settings the engine uses."""

    def get(self, request):
        conf = settings.ESTIMATOR
        return Response({
            "building_types": [{"value": v, "label": l} for v, l in BuildingType.choices],
            "quality_tiers": [{"value": v, "label": l} for v, l in QualityTier.choices],
            "locations": [{"value": k.title(), "label": k.title()} for k in engine.LOCATION_FACTOR],
            "categories": [{"value": c, "title": engine.CATEGORY_TITLES[c]}
                           for c in engine.CATEGORY_ORDER],
            "weights": engine.WEIGHTS,
            "annual_escalation": conf["ANNUAL_ESCALATION"],
            "vat_rate": conf["VAT_RATE"],
            "default_k": conf["DEFAULT_K"],
        })


class PastQuotationViewSet(viewsets.ModelViewSet):
    """/api/quotations/ - list, add, edit, delete past quotations; POST upload/ for CSV."""
    queryset = PastQuotation.objects.prefetch_related("items").all()
    serializer_class = PastQuotationSerializer
    pagination_class = SmallPagination

    @action(detail=False, methods=["post"], url_path="upload",
            parser_classes=[MultiPartParser, FormParser])
    def upload(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "Attach a CSV file in the 'file' field."}, status=400)
        try:
            result = import_quotations_csv(uploaded)
        except CSVFormatError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(result)


class EstimateViewSet(ReadOnlyModelViewSet):
    """/api/estimates/ - saved estimates (read only)."""
    queryset = Estimate.objects.all()
    serializer_class = EstimateSerializer
    pagination_class = SmallPagination
