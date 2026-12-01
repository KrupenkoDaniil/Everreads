from urllib.parse import urlencode

from django.contrib import admin, messages
from django.db import DatabaseError
from django.urls import reverse
from django.utils.html import format_html

from .infrastructure.db.catalog_impl import DjangoEditionRepository
from .infrastructure.db.isbn_impl import DjangoIsbnRequestRepository
from .infrastructure.integrations.google_books import google_books_url
from .models import Author, Edition, Genre, IsbnRequest, IsbnRequestAttempt


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ("title", "isbn", "publication_year")
    search_fields = ("title", "isbn")
    filter_horizontal = ("authors", "genres")


class IsbnRequestAttemptInline(admin.TabularInline):
    model = IsbnRequestAttempt
    fields = ("checked_at", "source", "outcome", "http_status", "detail")
    readonly_fields = fields
    ordering = ("checked_at", "pk")
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(IsbnRequest)
class IsbnRequestAdmin(admin.ModelAdmin):
    list_display = ("isbn", "status", "requester_id", "submitted_at", "edition")
    list_filter = ("status",)
    search_fields = ("isbn",)
    ordering = ("-submitted_at",)
    readonly_fields = ("isbn", "status", "requester_id", "submitted_at", "edition", "manual_links")
    inlines = (IsbnRequestAttemptInline,)
    actions = ("retry_import", "link_existing", "reject_requests")

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj is not None and obj.status != IsbnRequest.Status.REVIEW:
            return (*fields, "rejection_reason")
        return fields

    def save_model(self, request, obj, form, change):
        IsbnRequest.objects.filter(pk=obj.pk, status=IsbnRequest.Status.REVIEW).update(
            rejection_reason=obj.rejection_reason.strip()
        )

    @admin.display(description="Ручное добавление")
    def manual_links(self, obj):
        if obj.status not in (IsbnRequest.Status.PENDING, IsbnRequest.Status.REVIEW):
            return "—"
        add_url = reverse("admin:catalog_edition_add") + "?" + urlencode({"isbn": obj.isbn})
        return format_html(
            '<a href="{}">Посмотреть в Google Книгах</a> · <a href="{}">Добавить издание</a>',
            google_books_url(obj.isbn), add_url,
        )

    @admin.action(permissions=["change"], description="Повторить поиск для выбранных заявок")
    def retry_import(self, request, queryset):
        from config.wiring import build_isbn_request_service

        service = build_isbn_request_service()
        requests = DjangoIsbnRequestRepository()
        for entry in queryset.filter(status__in=(IsbnRequest.Status.PENDING, IsbnRequest.Status.REVIEW)):
            try:
                edition_id = service.process_request(entry.pk, entry.isbn, requests)
            except DatabaseError:
                self.message_user(request, f"{entry.isbn} — не удалось сохранить результат.", messages.ERROR)
                continue
            message = "издание в каталоге" if edition_id is not None else "ожидает решения"
            self.message_user(request, f"{entry.isbn} — {message}.")

    @admin.action(permissions=["change"], description="Связать с изданием, добавленным вручную")
    def link_existing(self, request, queryset):
        repository = DjangoEditionRepository()
        for entry in queryset.filter(status=IsbnRequest.Status.REVIEW):
            edition_id = repository.find_by_isbn(entry.isbn)
            if edition_id is None:
                self.message_user(request, f"{entry.isbn} — добавьте издание с этим ISBN.", messages.WARNING)
                continue
            IsbnRequest.objects.filter(pk=entry.pk, status=IsbnRequest.Status.REVIEW).update(
                status=IsbnRequest.Status.ADDED, edition_id=edition_id, rejection_reason=""
            )

    @admin.action(permissions=["change"], description="Отклонить заявки с заполненной причиной")
    def reject_requests(self, request, queryset):
        needs_review = queryset.filter(status=IsbnRequest.Status.REVIEW)
        count = needs_review.exclude(rejection_reason="").update(status=IsbnRequest.Status.REJECTED)
        self.message_user(request, f"Отклонено: {count}. Перед отклонением заполните причину в карточке заявки.")
