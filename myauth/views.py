from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LogoutView
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View

from .models import Profile


class AvatarUploadForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["avatar"]
        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
        }


class ProfileEditForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False, label="Имя")
    last_name = forms.CharField(max_length=150, required=False, label="Фамилия")
    email = forms.EmailField(required=False, label="Email")

    class Meta:
        model = Profile
        fields = ["bio", "avatar"]
        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields["first_name"].initial = self.instance.user.first_name
            self.fields["last_name"].initial = self.instance.user.last_name
            self.fields["email"].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile.save()
        return profile


def can_edit_profile(actor: User, target_user: User) -> bool:
    return bool(actor.is_authenticated and (actor.is_staff or actor.pk == target_user.pk))


class MyLogoutView(LogoutView):
    next_page = reverse_lazy("myauth:login")


class RegisterView(View):
    template_name = "myauth/register.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        form = UserCreationForm()
        return render(request, self.template_name, context={"form": form})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.get_or_create(user=user)
            login(request, user)
            return redirect(reverse_lazy("myauth:login"))
        return render(request, self.template_name, context={"form": form})


@login_required
def about_me(request: HttpRequest) -> HttpResponse:
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = AvatarUploadForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("myauth:about_me")
    else:
        form = AvatarUploadForm(instance=profile)

    return render(
        request,
        "myauth/about_me.html",
        context={
            "profile_user": request.user,
            "profile": profile,
            "avatar_form": form,
        },
    )


def users_list(request: HttpRequest) -> HttpResponse:
    users = User.objects.select_related("profile").order_by("id")
    return render(request, "myauth/users_list.html", context={"users": users})


def user_detail(request: HttpRequest, pk: int) -> HttpResponse:
    target_user = get_object_or_404(User.objects.select_related("profile"), pk=pk)
    profile, _ = Profile.objects.get_or_create(user=target_user)
    allow_edit = can_edit_profile(request.user, target_user)

    return render(
        request,
        "myauth/user_detail.html",
        context={
            "target_user": target_user,
            "profile": profile,
            "allow_edit": allow_edit,
        },
    )


@login_required
def profile_update(request: HttpRequest, pk: int) -> HttpResponse:
    target_user = get_object_or_404(User.objects.select_related("profile"), pk=pk)
    if not can_edit_profile(request.user, target_user):
        raise PermissionDenied("Недостаточно прав для редактирования этого профиля.")

    profile, _ = Profile.objects.get_or_create(user=target_user)

    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("myauth:user_detail", pk=target_user.pk)
    else:
        form = ProfileEditForm(instance=profile)

    return render(
        request,
        "myauth/profile_update.html",
        context={
            "target_user": target_user,
            "profile": profile,
            "form": form,
        },
    )