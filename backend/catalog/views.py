from django.http import HttpRequest, HttpResponse


def index(request: HttpRequest) -> HttpResponse:
    return HttpResponse("Каталог Everreads", content_type="text/plain; charset=utf-8")
