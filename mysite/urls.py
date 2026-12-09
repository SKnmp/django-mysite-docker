from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from shopapp.sitemap import ShopSitemap

sitemaps = {
    "shop": ShopSitemap,
}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("myauth.urls")),
    path("shop/", include("shopapp.urls")),
    path("blog/", include("blogapp.urls")),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)