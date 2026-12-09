from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    LatestProductsFeed,
    OrderCreateView,
    OrderDeleteView,
    OrderDetailView,
    OrderExportView,
    OrderListView,
    OrderUpdateView,
    OrderViewSet,
    ProductArchiveView,
    ProductCreateView,
    ProductDetailView,
    ProductListView,
    ProductUpdateView,
    ProductViewSet,
    UserOrdersExportView,
    UserOrdersListView,
)

app_name = "shopapp"

router = DefaultRouter()
router.register("products", ProductViewSet)
router.register("orders", OrderViewSet)

urlpatterns = [
    path("api/", include(router.urls)),
    path("products/", ProductListView.as_view(), name="products_list"),
    path("products/create/", ProductCreateView.as_view(), name="product_create"),
    path("products/<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
    path("products/<int:pk>/update/", ProductUpdateView.as_view(), name="product_update"),
    path("products/<int:pk>/archive/", ProductArchiveView.as_view(), name="product_archive"),
    path("products/latest/feed/", LatestProductsFeed(), name="products_feed"),
    path("orders/", OrderListView.as_view(), name="orders_list"),
    path("orders/export/", OrderExportView.as_view(), name="orders_export"),
    path("orders/create/", OrderCreateView.as_view(), name="order_create"),
    path("orders/<int:pk>/", OrderDetailView.as_view(), name="order_detail"),
    path("orders/<int:pk>/update/", OrderUpdateView.as_view(), name="order_update"),
    path("orders/<int:pk>/delete/", OrderDeleteView.as_view(), name="order_delete"),
    path("users/<int:user_id>/orders/", UserOrdersListView.as_view(), name="user_orders"),
    path(
        "users/<int:user_id>/orders/export/",
        UserOrdersExportView.as_view(),
        name="user_orders_export",
    ),
]