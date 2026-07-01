from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from lms.models import (
    User, Module, Lesson, Assignment, Submission, Quiz, Question, Attempt, Certificate
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model."""
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password', 'first_name', 'last_name', 'is_staff', 'is_active'),
        }),
    )


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'course', 'order', 'tenant_id')
    list_filter = ('tenant_id', 'course')
    search_fields = ('title', 'course')
    ordering = ('course', 'order')


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'module', 'order', 'content_type', 'tenant_id')
    list_filter = ('tenant_id', 'content_type', 'module__course')
    search_fields = ('title', 'content')
    ordering = ('module', 'order')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'module', 'due_date', 'max_score', 'tenant_id')
    list_filter = ('tenant_id', 'due_date', 'module__course')
    search_fields = ('title', 'description')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'assignment', 'student', 'score', 'graded_at', 'tenant_id')
    list_filter = ('tenant_id', 'graded_at', 'assignment__module__course')
    search_fields = ('student', 'content')


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'module', 'pass_score', 'time_limit_minutes', 'tenant_id')
    list_filter = ('tenant_id', 'module__course')
    search_fields = ('title',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'quiz', 'text', 'type', 'score', 'tenant_id')
    list_filter = ('tenant_id', 'type', 'quiz')
    search_fields = ('text',)


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'quiz', 'student', 'score', 'passed', 'attempted_at', 'tenant_id')
    list_filter = ('tenant_id', 'passed', 'quiz')
    search_fields = ('student',)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'course', 'issued_at', 'tenant_id')
    list_filter = ('tenant_id', 'course')
    search_fields = ('student', 'course')
