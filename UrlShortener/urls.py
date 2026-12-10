from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include, re_path

from UrlShortener import web

from UrlShortener_auth.views import Register, Login
from UrlShortener_urls.views import UrlView, RedirectToLongURL, RetrieveUrlVisitAnalytics

admin.site.site_header = "UrlShortener Url Shortener Administration Site"
admin.site.site_title = "Portal"
admin.site.index_title = "UrlShortener Admin"

auth_patterns = [
    path('register/', Register.as_view(), name='register-user'),
    path('login/', Login.as_view(), name='login-user'),
]

url_patterns = [
    path('', UrlView.as_view(), name='url-view'),
    re_path(r'^(?P<pk>\d+)/analytics/(?P<days>\d+)/$', RetrieveUrlVisitAnalytics.as_view(), name='retrieve-url-analytics'),
]

version1_patterns = [
    path('auth/', include(auth_patterns)),
    path('url/', include(url_patterns)),
]

api_patterns = [
    path('v1/', include(version1_patterns), name='version-1')
]

urlpatterns = [
    path('', web.home, name='web-home'),
    path('signup/', web.signup, name='web-signup'),
    path('login/', auth_views.LoginView.as_view(form_class=web.SignInForm, next_page='dashboard', redirect_authenticated_user=True), name='web-login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='web-home'), name='web-logout'),
    path('links/', web.dashboard, name='dashboard'),
    path('links/visit-counts/', web.visit_counts, name='visit-counts'),
    path('links/<int:pk>/analytics/', web.link_analytics, name='link-analytics'),
    path('links/<int:pk>/qr/', web.download_qr, name='download-qr'),
    path('admin/', admin.site.urls),

    path('api/', include(api_patterns)),

    re_path(r'^r/(?P<hash>\w+)/$', RedirectToLongURL, name='redirect-to-source-url')
]
