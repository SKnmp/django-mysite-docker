from django.contrib.auth.views import LoginView
from django.urls import path

from .views import (
    MyLogoutView,
    RegisterView,
    about_me,
    profile_update,
    user_detail,
    users_list,
)

app_name = "myauth"

urlpatterns = [
    path(
        "login/",
        LoginView.as_view(
            template_name="myauth/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", MyLogoutView.as_view(), name="logout"),
    path("register/", RegisterView.as_view(), name="register"),
    path("about-me/", about_me, name="about_me"),
    path("users/", users_list, name="users_list"),
    path("users/<int:pk>/", user_detail, name="user_detail"),
    path("users/<int:pk>/edit/", profile_update, name="profile_update"),
]