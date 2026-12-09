from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin,
)
from django.contrib.auth.models import User
from django.contrib.syndication.views import Feed
from django.core.cache import cache
from django.core.serializers import serialize
from django.http import HttpRequest, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.viewsets import ModelViewSet

from .models import Order, Product
from .serializers import OrderSerializer, ProductSerializer


class ProductListView(ListView):
    template_name = "shopapp/products-list.html"
    context_object_name = "products"

    def get_queryset(self):
        return Product.objects.filter(archived=False)


class ProductDetailView(DetailView):
    model = Product
    template_name = "shopapp/product-detail.html"
    context_object_name = "product"


class ProductCreateView(PermissionRequiredMixin, CreateView):
    model = Product
    template_name = "shopapp/product-form.html"
    fields = ["name", "description", "price", "discount"]
    success_url = reverse_lazy("shopapp:products_list")
    permission_required = "shopapp.add_product"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class ProductUpdateView(UserPassesTestMixin, UpdateView):
    model = Product
    template_name = "shopapp/product-form.html"
    fields = ["name", "description", "price", "discount"]

    def test_func(self) -> bool:
        user = self.request.user
        return bool(user.is_authenticated and user.is_staff)

    def get_success_url(self):
        return reverse("shopapp:product_detail", kwargs={"pk": self.object.pk})


class ProductArchiveView(DeleteView):
    model = Product
    template_name = "shopapp/product-confirm-archive.html"
    context_object_name = "product"
    success_url = reverse_lazy("shopapp:products_list")

    def form_valid(self, form):
        self.object.archived = True
        self.object.save(update_fields=["archived"])
        return HttpResponseRedirect(self.get_success_url())


class OrderListView(ListView):
    template_name = "shopapp/orders-list.html"
    context_object_name = "orders"

    def get_queryset(self):
        return (
            Order.objects.select_related("user")
            .prefetch_related("products")
            .order_by("-created_at")
        )


class UserOrdersListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = "shopapp/user-orders-list.html"
    context_object_name = "orders"

    def get_queryset(self):
        self.owner = get_object_or_404(User, pk=self.kwargs["user_id"])
        return (
            Order.objects.select_related("user")
            .prefetch_related("products")
            .filter(user=self.owner)
            .order_by("pk")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["owner"] = self.owner
        return context


class UserOrdersExportView(LoginRequiredMixin, View):
    cache_timeout = 300

    def get(self, request: HttpRequest, user_id: int) -> JsonResponse:
        owner = get_object_or_404(User, pk=user_id)
        cache_key = f"user_{owner.pk}_orders_export"

        cached_orders = cache.get(cache_key)
        if cached_orders is not None:
            return JsonResponse({"orders": cached_orders})

        orders = (
            Order.objects.select_related("user")
            .prefetch_related("products")
            .filter(user=owner)
            .order_by("pk")
        )
        serialized_orders = serialize("json", orders)
        cache.set(cache_key, serialized_orders, timeout=self.cache_timeout)

        return JsonResponse({"orders": serialized_orders})


class OrderDetailView(PermissionRequiredMixin, DetailView):
    model = Order
    template_name = "shopapp/order-detail.html"
    context_object_name = "order"
    permission_required = "shopapp.view_order"

    def get_queryset(self):
        return Order.objects.select_related("user").prefetch_related("products")


class OrderExportView(UserPassesTestMixin, View):
    def test_func(self) -> bool:
        user = self.request.user
        return bool(user.is_authenticated and user.is_staff)

    def get(self, request):
        orders = (
            Order.objects.select_related("user")
            .prefetch_related("products")
            .order_by("pk")
        )
        orders_data = [
            {
                "id": order.pk,
                "delivery_address": order.delivery_address,
                "promocode": order.promocode,
                "user_id": order.user_id,
                "products": [product.pk for product in order.products.all()],
            }
            for order in orders
        ]
        return JsonResponse({"orders": orders_data})


class OrderCreateView(CreateView):
    model = Order
    template_name = "shopapp/order-form.html"
    fields = ["user", "products", "delivery_address", "promocode"]
    success_url = reverse_lazy("shopapp:orders_list")


class OrderUpdateView(UpdateView):
    model = Order
    template_name = "shopapp/order-form.html"
    fields = ["user", "products", "delivery_address", "promocode"]

    def get_success_url(self):
        return reverse("shopapp:order_detail", kwargs={"pk": self.object.pk})


class OrderDeleteView(DeleteView):
    model = Order
    template_name = "shopapp/order-confirm-delete.html"
    success_url = reverse_lazy("shopapp:orders_list")


class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    search_fields = [
        "name",
        "description",
    ]
    ordering_fields = [
        "pk",
        "name",
        "price",
    ]


class OrderViewSet(ModelViewSet):
    queryset = Order.objects.select_related("user").prefetch_related("products")
    serializer_class = OrderSerializer
    filter_backends = [
        DjangoFilterBackend,
        OrderingFilter,
    ]
    filterset_fields = [
        "user",
        "promocode",
        "delivery_address",
    ]
    ordering_fields = [
        "pk",
        "user",
        "created_at",
    ]


class LatestProductsFeed(Feed):
    title = "Products (latest)"
    description = "Updates on changes and additions to products"
    link = reverse_lazy("shopapp:products_list")

    def items(self):
        return (
            Product.objects.filter(archived=False)
            .order_by("-created_at")[:10]
        )

    def item_title(self, item: Product):
        return item.name

    def item_description(self, item: Product):
        return item.description