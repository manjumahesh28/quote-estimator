from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from quotes import views

router = DefaultRouter()
router.register("quotations", views.PastQuotationViewSet, basename="quotation")
router.register("estimates", views.EstimateViewSet, basename="estimate")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", views.health),
    path("api/estimate/", views.EstimateView.as_view()),
    path("api/meta/", views.MetaView.as_view()),
    path("api/", include(router.urls)),
]
