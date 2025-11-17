from django.urls import include, path

urlpatterns = [
    path("v1/", include("main.api.v1.urls")),
]


