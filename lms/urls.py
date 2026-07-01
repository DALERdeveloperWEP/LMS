from django.urls import path, include
from rest_framework.routers import DefaultRouter
from lms.views import (
    ModuleViewSet, LessonViewSet, AssignmentViewSet, SubmissionViewSet,
    QuizViewSet, QuestionViewSet, CertificateViewSet, StudentProgressView
)

router = DefaultRouter()
router.register(r'modules', ModuleViewSet, basename='module')
router.register(r'lessons', LessonViewSet, basename='lesson')
router.register(r'assignments', AssignmentViewSet, basename='assignment')
router.register(r'submissions', SubmissionViewSet, basename='submission')
router.register(r'quizzes', QuizViewSet, basename='quiz')
router.register(r'questions', QuestionViewSet, basename='question')
router.register(r'certificates', CertificateViewSet, basename='certificate')

urlpatterns = [
    # Custom API endpoints
    path('students/<str:student_id>/progress/', StudentProgressView.as_view(), name='student-progress'),
    # Viewsets endpoints
    path('', include(router.urls)),
]
