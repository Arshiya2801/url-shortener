import re

from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import password_validators_help_text_html, validate_password
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from UrlShortener_auth.models import User
from UrlShortener_urls.models import Url


class SignUpForm(forms.ModelForm):
    email = forms.EmailField(max_length=100)
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        strip=False,
        help_text=password_validators_help_text_html(),
    )

    class Meta:
        model = User
        fields = ("name", "email", "password")

    def clean(self):
        data = super().clean()
        if "password" in data:
            email = data.get("email", "")
            user = User(username=email, email=email, name=data.get("name", ""))
            try:
                validate_password(data["password"], user)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class SignInForm(AuthenticationForm):
    username = forms.EmailField(label='Email', max_length=100)


class ShortLinkForm(forms.Form):
    url = forms.URLField(
        label="Destination URL",
        max_length=200,
        assume_scheme="https",
        widget=forms.URLInput(attrs={"placeholder": "https://example.com/your-long-link"}),
    )
    alias = forms.RegexField(
        label="Custom alias",
        regex=r"^[A-Za-z0-9_]+$",
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "my_link"}),
        error_messages={"invalid": "Use letters, numbers, and underscores."},
    )

    def clean_url(self):
        url = self.cleaned_data["url"]
        if not url.lower().startswith(("https://", "http://")):
            raise forms.ValidationError("Enter an HTTP or HTTPS URL.")
        return url


@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
        except IntegrityError:
            form.add_error("email", "An account already uses this email.")
        else:
            login(request, user)
            return redirect("dashboard")
    return render(request, "registration/signup.html", {"form": form})


def home(request):
    return render(request, "shortener/home.html")


def links_with_counts(user):
    return Url.objects.filter(creator=user).annotate(visit_count=Count("visits"))


@never_cache
@require_GET
def visit_counts(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Sign in to view visits."}, status=401)
    counts = dict(links_with_counts(request.user).values_list("pk", "visit_count"))
    return JsonResponse({"counts": counts})


@login_required(login_url="web-login")
@require_http_methods(["GET", "POST"])
def dashboard(request):
    form = ShortLinkForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                link = Url.create_url(
                    creator=request.user,
                    url=form.cleaned_data["url"],
                    hash=form.cleaned_data["alias"],
                )
        except ValueError:
            form.add_error("alias", "That alias is unavailable. Try a different one.")
        else:
            request.session["new_short_link"] = link.pk
            return redirect("dashboard")

    links = links_with_counts(request.user).order_by("-created_at", "-pk")
    recent_id = request.session.pop("new_short_link", None)
    recent_url = None
    for link in links:
        if re.fullmatch(r"\w+", link.hash):
            path = reverse("redirect-to-source-url", kwargs={"hash": link.hash})
            link.public_url = request.build_absolute_uri(path)
        else:
            link.public_url = link.shorten_url
        if link.pk == recent_id:
            recent_url = link.public_url
    return render(
        request, "shortener/dashboard.html",
        {"form": form, "links": links, "recent_url": recent_url},
    )
