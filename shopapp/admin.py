import csv
from io import TextIOWrapper

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import path

from .admin_mixins import ExportAsCSVMixin
from .forms import CsvImportForm
from .models import Order, Product

User = get_user_model()


class OrderInline(admin.TabularInline):
    model = Product.orders.through


@admin.action(description="Archive products")
def mark_archived(modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet):
    queryset.update(archived=True)


@admin.action(description="Unarchive products")
def mark_unarchived(modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet):
    queryset.update(archived=False)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin, ExportAsCSVMixin):
    actions = [
        mark_archived,
        mark_unarchived,
        "export_csv",
    ]
    inlines = [
        OrderInline,
    ]
    list_display = "pk", "name", "description_short", "price", "discount", "archived"
    list_display_links = "pk", "name"
    ordering = "-name", "pk"
    search_fields = "name", "description"
    fieldsets = [
        (None, {
            "fields": ("name", "description"),
        }),
        ("Price options", {
            "fields": ("price", "discount"),
            "classes": ("wide", "collapse"),
        }),
        ("Extra options", {
            "fields": ("archived",),
            "classes": ("collapse",),
            "description": "Extra options. Field 'archived' is for soft delete",
        }),
    ]

    def description_short(self, obj: Product) -> str:
        if len(obj.description) < 48:
            return obj.description
        return obj.description[:48] + "..."


class ProductInline(admin.StackedInline):
    model = Order.products.through


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    change_list_template = "shopapp/orders_changelist.html"
    inlines = [
        ProductInline,
    ]
    list_display = "delivery_address", "promocode", "created_at", "user_verbose"

    def get_queryset(self, request):
        return Order.objects.select_related("user").prefetch_related("products")

    def user_verbose(self, obj: Order) -> str:
        return obj.user.first_name or obj.user.username

    def import_csv(self, request: HttpRequest) -> HttpResponse:
        if request.method == "GET":
            form = CsvImportForm()
            context = {
                "form": form,
                "title": "Import orders from CSV",
            }
            return render(request, "admin/csv_form.html", context)

        form = CsvImportForm(request.POST, request.FILES)
        if not form.is_valid():
            context = {
                "form": form,
                "title": "Import orders from CSV",
            }
            return render(request, "admin/csv_form.html", context, status=400)

        csv_file = form.cleaned_data["csv_file"]
        text_stream = TextIOWrapper(csv_file.file, encoding="utf-8")
        reader = csv.DictReader(text_stream)

        for row in reader:
            user_id = (row.get("user_id") or "").strip()
            user = User.objects.filter(pk=user_id).first() if user_id.isdigit() else request.user
            if user is None:
                user = request.user

            order = Order.objects.create(
                delivery_address=(row.get("delivery_address") or "").strip(),
                promocode=(row.get("promocode") or "").strip(),
                user=user,
            )

            raw_product_ids = row.get("product_ids") or ""
            product_ids = [
                int(pid.strip())
                for pid in raw_product_ids.replace(",", ";").split(";")
                if pid.strip().isdigit()
            ]
            if product_ids:
                products = Product.objects.filter(pk__in=product_ids)
                order.products.set(products)

        self.message_user(request, "Orders imported successfully from CSV.")
        return redirect("admin:shopapp_order_changelist")

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "import-csv/",
                self.admin_site.admin_view(self.import_csv),
                name="shopapp_order_import_csv",
            ),
        ]
        return custom_urls + urls