from decimal import Decimal

from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.core.serializers import serialize
from django.test import TestCase
from django.urls import reverse

from shopapp.models import Order, Product


class ProductViewsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="product_tester",
            password="testpassword123",
        )
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])

        add_perm = Permission.objects.get(codename="add_product")
        change_perm = Permission.objects.get(codename="change_product")
        self.user.user_permissions.add(add_perm, change_perm)
        self.client.force_login(self.user)

        self.active_product = Product.objects.create(
            name="Active Laptop",
            description="Good laptop",
            price=Decimal("1500.00"),
            discount=10,
            archived=False,
            created_by=self.user,
        )
        self.archived_product = Product.objects.create(
            name="Archived Phone",
            description="Old phone",
            price=Decimal("500.00"),
            discount=0,
            archived=True,
            created_by=self.user,
        )

    def test_products_list_shows_only_non_archived_and_detail_links(self):
        url = reverse("shopapp:products_list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.active_product.name)
        self.assertNotContains(response, self.archived_product.name)
        self.assertContains(
            response,
            reverse("shopapp:product_detail", kwargs={"pk": self.active_product.pk}),
        )

    def test_product_detail_has_required_links(self):
        url = reverse("shopapp:product_detail", kwargs={"pk": self.active_product.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.active_product.name)
        self.assertContains(response, reverse("shopapp:products_list"))
        self.assertContains(
            response,
            reverse("shopapp:product_update", kwargs={"pk": self.active_product.pk}),
        )
        self.assertContains(
            response,
            reverse("shopapp:product_archive", kwargs={"pk": self.active_product.pk}),
        )

    def test_product_create_get_and_post(self):
        url = reverse("shopapp:product_create")
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(
            url,
            data={
                "name": "New Keyboard",
                "description": "Mechanical",
                "price": "120.50",
                "discount": 5,
            },
        )
        self.assertRedirects(post_response, reverse("shopapp:products_list"))
        self.assertTrue(Product.objects.filter(name="New Keyboard").exists())

    def test_product_update_get_and_post(self):
        url = reverse("shopapp:product_update", kwargs={"pk": self.active_product.pk})
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, self.active_product.name)

        post_response = self.client.post(
            url,
            data={
                "name": "Updated Laptop",
                "description": "Updated description",
                "price": "1400.00",
                "discount": 15,
            },
        )
        self.assertRedirects(
            post_response,
            reverse("shopapp:product_detail", kwargs={"pk": self.active_product.pk}),
        )
        self.active_product.refresh_from_db()
        self.assertEqual(self.active_product.name, "Updated Laptop")
        self.assertEqual(self.active_product.price, Decimal("1400.00"))

    def test_product_archive_get_and_post_soft_delete(self):
        url = reverse("shopapp:product_archive", kwargs={"pk": self.active_product.pk})
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, self.active_product.name)

        post_response = self.client.post(url)
        self.assertRedirects(post_response, reverse("shopapp:products_list"))
        self.active_product.refresh_from_db()
        self.assertTrue(self.active_product.archived)


class OrderViewsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testbuyer",
            password="testpassword123",
        )
        self.product_1 = Product.objects.create(
            name="Mouse",
            price=Decimal("50.00"),
        )
        self.product_2 = Product.objects.create(
            name="Monitor",
            price=Decimal("300.00"),
        )
        self.order = Order.objects.create(
            user=self.user,
            delivery_address="Main street 1",
            promocode="SALE10",
        )
        self.order.products.set([self.product_1, self.product_2])

        permission = Permission.objects.get(codename="view_order")
        self.user.user_permissions.add(permission)
        self.client.force_login(self.user)

    def test_orders_list_shows_user_products_and_detail_link(self):
        url = reverse("shopapp:orders_list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse("shopapp:order_detail", kwargs={"pk": self.order.pk}),
        )

    def test_order_detail_shows_info_and_required_links(self):
        url = reverse("shopapp:order_detail", kwargs={"pk": self.order.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("shopapp:orders_list"))
        self.assertContains(
            response,
            reverse("shopapp:order_update", kwargs={"pk": self.order.pk}),
        )
        self.assertContains(
            response,
            reverse("shopapp:order_delete", kwargs={"pk": self.order.pk}),
        )

    def test_order_create_get_and_post(self):
        url = reverse("shopapp:order_create")
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(
            url,
            data={
                "user": self.user.pk,
                "products": [self.product_1.pk],
                "delivery_address": "Second street 2",
                "promocode": "NEW20",
            },
        )
        self.assertRedirects(post_response, reverse("shopapp:orders_list"))

    def test_order_update_get_and_post(self):
        url = reverse("shopapp:order_update", kwargs={"pk": self.order.pk})
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, "Main street 1")

        post_response = self.client.post(
            url,
            data={
                "user": self.user.pk,
                "products": [self.product_2.pk],
                "delivery_address": "Updated street 99",
                "promocode": "UPD",
            },
        )
        self.assertRedirects(
            post_response,
            reverse("shopapp:order_detail", kwargs={"pk": self.order.pk}),
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.delivery_address, "Updated street 99")
        self.assertEqual(list(self.order.products.all()), [self.product_2])

    def test_order_delete_get_and_post_hard_delete(self):
        url = reverse("shopapp:order_delete", kwargs={"pk": self.order.pk})
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(url)
        self.assertRedirects(post_response, reverse("shopapp:orders_list"))
        self.assertFalse(Order.objects.filter(pk=self.order.pk).exists())


class OrderDetailViewTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = User.objects.create_user(
            username="order_detail_viewer",
            password="testpassword123",
        )
        permission = Permission.objects.get(codename="view_order")
        cls.user.user_permissions.add(permission)

    @classmethod
    def tearDownClass(cls):
        cls.user.delete()
        super().tearDownClass()

    def setUp(self):
        self.client.force_login(self.user)
        self.order = Order.objects.create(
            delivery_address="Pushkina street 10",
            promocode="PROMO2026",
            user=self.user,
        )

    def tearDown(self):
        self.order.delete()

    def test_order_details(self):
        url = reverse("shopapp:order_detail", kwargs={"pk": self.order.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.order.delivery_address)
        self.assertContains(response, self.order.promocode)
        self.assertEqual(response.context["object"].pk, self.order.pk)


class OrdersExportTestCase(TestCase):
    fixtures = [
        "users.json",
        "products.json",
        "orders.json",
    ]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.staff_user = User.objects.create_user(
            username="staff_exporter",
            password="staffpassword123",
            is_staff=True,
        )

    @classmethod
    def tearDownClass(cls):
        cls.staff_user.delete()
        super().tearDownClass()

    def setUp(self):
        self.client.force_login(self.staff_user)

    def test_orders_export(self):
        url = reverse("shopapp:orders_export")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Content-Type"),
            "application/json",
        )

        orders_in_db = (
            Order.objects.select_related("user")
            .prefetch_related("products")
            .order_by("pk")
        )
        expected_orders = [
            {
                "id": order.pk,
                "delivery_address": order.delivery_address,
                "promocode": order.promocode,
                "user_id": order.user_id,
                "products": [product.pk for product in order.products.all()],
            }
            for order in orders_in_db
        ]

        self.assertEqual(response.json(), {"orders": expected_orders})


class UserOrdersCacheAndExportTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.viewer = User.objects.create_user(
            username="viewer_user",
            password="testpassword123",
        )
        self.target_user = User.objects.create_user(
            username="target_buyer",
            password="testpassword123",
        )
        self.other_user = User.objects.create_user(
            username="other_buyer",
            password="testpassword123",
        )
        self.empty_user = User.objects.create_user(
            username="empty_buyer",
            password="testpassword123",
        )

        self.product = Product.objects.create(
            name="Headset",
            price=Decimal("90.00"),
        )
        self.order_1 = Order.objects.create(
            user=self.target_user,
            delivery_address="Target addr 1",
            promocode="T1",
        )
        self.order_2 = Order.objects.create(
            user=self.target_user,
            delivery_address="Target addr 2",
            promocode="T2",
        )
        self.order_1.products.add(self.product)
        self.order_2.products.add(self.product)

        self.other_order = Order.objects.create(
            user=self.other_user,
            delivery_address="Other user addr",
            promocode="OTHER",
        )

    def tearDown(self):
        cache.clear()

    def test_user_orders_anonymous_redirect(self):
        url = reverse("shopapp:user_orders", kwargs={"user_id": self.target_user.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_user_orders_not_found_returns_404(self):
        self.client.force_login(self.viewer)
        url = reverse("shopapp:user_orders", kwargs={"user_id": 999999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_user_orders_list_and_template_cache_isolation(self):
        self.client.force_login(self.viewer)
        url = reverse("shopapp:user_orders", kwargs={"user_id": self.target_user.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f"Пользователь {self.target_user.username} выполнил следующие заказы",
        )
        self.assertContains(response, "Target addr 1")
        self.assertContains(response, "Target addr 2")
        self.assertNotContains(response, "Other user addr")

        # Пока заказы в шаблонном кеше, новый заказ не появится до истечения кеша
        new_order = Order.objects.create(
            user=self.target_user,
            delivery_address="Cached hidden addr",
            promocode="CACHED",
        )
        cached_response = self.client.get(url)
        self.assertNotContains(cached_response, new_order.delivery_address)

        # Страница другого пользователя имеет свой кеш и не смешивается
        other_url = reverse("shopapp:user_orders", kwargs={"user_id": self.other_user.pk})
        other_response = self.client.get(other_url)
        self.assertContains(other_response, "Other user addr")
        self.assertNotContains(other_response, "Target addr 1")

    def test_user_orders_empty_message(self):
        self.client.force_login(self.viewer)
        url = reverse("shopapp:user_orders", kwargs={"user_id": self.empty_user.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f"У пользователя {self.empty_user.username} ещё нет заказов",
        )

    def test_user_orders_export_not_found_returns_404(self):
        self.client.force_login(self.viewer)
        url = reverse("shopapp:user_orders_export", kwargs={"user_id": 999999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_user_orders_export_json_and_low_level_cache(self):
        self.client.force_login(self.viewer)
        url = reverse("shopapp:user_orders_export", kwargs={"user_id": self.target_user.pk})

        first_response = self.client.get(url)
        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(first_response.headers.get("Content-Type"), "application/json")

        expected_orders = Order.objects.filter(user=self.target_user).order_by("pk")
        expected_serialized = serialize("json", expected_orders)
        self.assertEqual(first_response.json(), {"orders": expected_serialized})

        with self.assertNumQueries(3):
            second_response = self.client.get(url)

        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(second_response.json(), {"orders": expected_serialized})