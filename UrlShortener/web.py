import re
from datetime import datetime, time, timedelta
from io import BytesIO

import qrcode
from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import password_validators_help_text_html, validate_password
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from qrcode.image.pure import PyPNGImage

from UrlShortener_auth.models import User
from UrlShortener_urls.models import Url


NEWEST_FIRST = ("-created_at", "-pk")
MOST_VISITED_FIRST = ("-visit_count", *NEWEST_FIRST)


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


def public_url(request, link):
    if not re.fullmatch(r"\w+", link.hash):
        return link.shorten_url
    path = reverse("redirect-to-source-url", kwargs={"hash": link.hash})
    return request.build_absolute_uri(path)


@never_cache
@require_GET
def visit_counts(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Sign in to view visits."}, status=401)
    links = links_with_counts(request.user)
    ranked = request.GET.get("sort") == "visited"
    if ranked:
        links = links.order_by(*MOST_VISITED_FIRST)
    counts = dict(links.values_list("pk", "visit_count"))
    response = {"counts": counts}
    if ranked:
        response["order"] = list(counts)
    return JsonResponse(response)


@never_cache
@login_required(login_url="web-login")
@require_GET
def link_analytics(request, pk):
    link = get_object_or_404(links_with_counts(request.user), pk=pk)
    local_zone = timezone.get_current_timezone()
    today = timezone.localdate(timezone=local_zone)
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    start = datetime.combine(days[0], time.min, tzinfo=local_zone)
    end = datetime.combine(today + timedelta(days=1), time.min, tzinfo=local_zone)
    visits_by_day = dict(
        link.visits.filter(created_at__gte=start, created_at__lt=end)
        .annotate(day=TruncDate("created_at", tzinfo=local_zone))
        .values("day")
        .annotate(total=Count("pk"))
        .values_list("day", "total")
    )
    peak = max(visits_by_day.values(), default=1)
    chart = [
        {"date": day, "count": visits_by_day.get(day, 0), "height": 100 * visits_by_day.get(day, 0) // peak}
        for day in days
    ]
    return render(request, "shortener/analytics.html", {
        "link": link,
        "short_url": public_url(request, link),
        "chart": chart,
        "period_total": sum(visits_by_day.values()),
        "timezone_name": timezone.get_current_timezone_name(),
    })


@never_cache
@login_required(login_url="web-login")
@require_GET
def download_qr(request, pk):
    link = get_object_or_404(Url, pk=pk, creator=request.user)
    image = qrcode.make(public_url(request, link), image_factory=PyPNGImage)
    image_file = BytesIO()
    image.save(image_file)
    image_file.seek(0)
    return FileResponse(image_file, as_attachment=True, filename=f"shortlink-{link.pk}.png", content_type="image/png")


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

    query = request.GET.get("q", "").strip()[:200]
    sort = "visited" if request.GET.get("sort") == "visited" else "newest"
    links = links_with_counts(request.user)
    if query:
        links = links.filter(Q(hash__icontains=query) | Q(url__icontains=query))
    links = links.order_by(*(MOST_VISITED_FIRST if sort == "visited" else NEWEST_FIRST))
    recent_id = request.session.pop("new_short_link", None)
    recent_url = None
    for link in links:
        link.public_url = public_url(request, link)
        if link.pk == recent_id:
            recent_url = link.public_url
    return render(
        request, "shortener/dashboard.html",
        {"form": form, "links": links, "recent_url": recent_url, "query": query, "sort": sort},
    )
