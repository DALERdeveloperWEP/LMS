from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from lms.models import (
    Module, Lesson, Assignment, Submission, Quiz, Question, Attempt, Certificate
)
from lms.serializers import (
    ModuleSerializer, LessonSerializer, AssignmentSerializer, SubmissionSerializer,
    QuizSerializer, QuestionSerializer, AttemptSerializer, CertificateSerializer
)
from lms.grading import grade_quiz_attempt
from lms.events import dispatch_event
from drf_spectacular.utils import extend_schema


@extend_schema(tags=['modules'])
class ModuleViewSet(viewsets.ModelViewSet):
    queryset = Module.objects.all()
    serializer_class = ModuleSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        course_id = self.request.query_params.get('course')
        if course_id:
            queryset = queryset.filter(course=course_id)
        return queryset


@extend_schema(tags=['lessons'])
class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        module_id = self.request.query_params.get('module')
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        return queryset


@extend_schema(tags=['assignments'])
class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        module_id = self.request.query_params.get('module')
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        return queryset

    @action(detail=True, methods=['post'], url_path='submit')
    def submit(self, request, pk=None):
        """
        POST /api/lms/v1/assignments/{id}/submit/
        Allows a student to submit their assignment.
        """
        assignment = self.get_object()
        data = request.data.copy()
        data['assignment'] = assignment.id

        serializer = SubmissionSerializer(data=data)
        if serializer.is_valid():
            submission = serializer.save()
            
            # Emit homework.submitted event
            dispatch_event('homework.submitted', {
                'submission_id': str(submission.id),
                'assignment_id': str(assignment.id),
                'student_id': str(submission.student),
                'submitted_at': timezone.now().isoformat()
            })
            
            return Response(SubmissionSerializer(submission).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='submissions')
    def submissions(self, request, pk=None):
        """
        GET /api/lms/v1/assignments/{id}/submissions/
        List submissions for a specific assignment.
        """
        assignment = self.get_object()
        submissions = Submission.objects.filter(assignment=assignment)
        serializer = SubmissionSerializer(submissions, many=True)
        return Response(serializer.data)


@extend_schema(tags=['submissions'])
class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.all()
    serializer_class = SubmissionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        student_id = self.request.query_params.get('student')
        assignment_id = self.request.query_params.get('assignment')
        if student_id:
            queryset = queryset.filter(student=student_id)
        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)
        return queryset

    @action(detail=True, methods=['post'], url_path='grade')
    def grade(self, request, pk=None):
        """
        POST /api/lms/v1/submissions/{id}/grade/
        Allows teachers/grading systems to grade a submission.
        """
        submission = self.get_object()
        score = request.data.get('score')
        feedback = request.data.get('feedback')

        if score is None:
            return Response({"score": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            score = int(score)
        except ValueError:
            return Response({"score": "Score must be an integer."}, status=status.HTTP_400_BAD_REQUEST)

        # Ensure score does not exceed assignment's max score
        max_score = submission.assignment.max_score
        if score < 0 or score > max_score:
            return Response(
                {"score": f"Score must be between 0 and assignment max score ({max_score})."},
                status=status.HTTP_400_BAD_REQUEST
            )

        submission.score = score
        submission.feedback = feedback
        submission.graded_at = timezone.now()
        submission.save()

        return Response(SubmissionSerializer(submission).data, status=status.HTTP_200_OK)


@extend_schema(tags=['quizzes'])
class QuizViewSet(viewsets.ModelViewSet):
    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        module_id = self.request.query_params.get('module')
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        return queryset

    @action(detail=True, methods=['post'], url_path='attempt')
    def attempt(self, request, pk=None):
        """
        POST /api/lms/v1/quizzes/{id}/attempt/
        Submits student quiz answers, grades them, and saves attempt score.
        """
        quiz = self.get_object()
        student_id = request.data.get('student')
        answers = request.data.get('answers')

        if not student_id:
            return Response({"student": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(answers, list):
            return Response({"answers": "Answers must be a list."}, status=status.HTTP_400_BAD_REQUEST)

        # Run auto-grading logic
        total_score, passed = grade_quiz_attempt(quiz, answers)

        attempt = Attempt.objects.create(
            quiz=quiz,
            student=student_id,
            answers=answers,
            score=total_score,
            passed=passed
        )

        return Response(AttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='questions')
    def questions(self, request, pk=None):
        """
        GET /api/lms/v1/quizzes/{id}/questions/ - List quiz questions.
        POST /api/lms/v1/quizzes/{id}/questions/ - Create question for this quiz.
        """
        quiz = self.get_object()
        
        if request.method == 'GET':
            questions = Question.objects.filter(quiz=quiz)
            serializer = QuestionSerializer(questions, many=True)
            return Response(serializer.data)
            
        elif request.method == 'POST':
            data = request.data.copy()
            data['quiz'] = quiz.id
            serializer = QuestionSerializer(data=data)
            if serializer.is_valid():
                question = serializer.save()
                return Response(QuestionSerializer(question).data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['questions'])
class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer
    # Remove lists from parent URLs since they are listed via Quiz details
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']


@extend_schema(tags=['certificates'])
class CertificateViewSet(viewsets.ModelViewSet):
    queryset = Certificate.objects.all()
    serializer_class = CertificateSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        student_id = self.request.query_params.get('student')
        if student_id:
            queryset = queryset.filter(student=student_id)
        return queryset

    @action(detail=False, methods=['post'], url_path='issue')
    def issue(self, request):
        """
        POST /api/lms/v1/certificates/issue/
        Issues a new course certificate to a student.
        """
        student_id = request.data.get('student')
        course_id = request.data.get('course')

        if not student_id or not course_id:
            return Response(
                {"detail": "Both 'student' and 'course' are required fields."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if certificate already exists
        exists = Certificate.objects.filter(student=student_id, course=course_id).first()
        if exists:
            return Response(CertificateSerializer(exists).data, status=status.HTTP_200_OK)

        certificate = Certificate.objects.create(
            student=student_id,
            course=course_id
        )

        # Emit certificate.issued event
        dispatch_event('certificate.issued', {
            'certificate_id': str(certificate.id),
            'student_id': str(student_id),
            'course_id': str(course_id),
            'issued_at': timezone.now().isoformat()
        })

        return Response(CertificateSerializer(certificate).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['progress'])
class StudentProgressView(APIView):
    """
    GET /api/lms/v1/students/{student_id}/progress/
    Returns calculated progress metrics.
    """
    def get(self, request, student_id):
        course_id = request.query_params.get('course')
        
        # Calculate dynamic mock parameters based on existing DB items
        modules_query = Module.objects.all()
        if course_id:
            modules_query = modules_query.filter(course=course_id)
            
        modules_count = modules_query.count()
        lessons_count = Lesson.objects.filter(module__in=modules_query).count()
        assignments_count = Assignment.objects.filter(module__in=modules_query).count()
        quizzes_count = Quiz.objects.filter(module__in=modules_query).count()
        
        # Student submissions and attempts
        submissions_count = Submission.objects.filter(
            student=student_id, assignment__module__in=modules_query
        ).count()
        
        attempts = Attempt.objects.filter(
            student=student_id, quiz__module__in=modules_query
        )
        attempts_count = attempts.count()
        passed_attempts_count = attempts.filter(passed=True).count()
        
        # Calculate Mock completion rate
        # Completed modules/lessons completion rate
        # We simulate progress by counting submission/attempt completion weights
        completed_lessons = min(lessons_count, submissions_count * 2 + passed_attempts_count)
        
        lesson_rate = 0.0
        if lessons_count > 0:
            lesson_rate = round((completed_lessons / lessons_count) * 100, 2)
            
        overall_rate = 0.0
        total_items = lessons_count + assignments_count + quizzes_count
        if total_items > 0:
            # Progress points = completed lessons + submissions + passed quizzes
            progress_points = completed_lessons + submissions_count + passed_attempts_count
            overall_rate = round((min(progress_points, total_items) / total_items) * 100, 2)
            
        response_data = {
            "student": student_id,
            "course": course_id,
            "total_modules": modules_count,
            "completed_lessons": completed_lessons,
            "total_lessons": lessons_count,
            "lesson_completion_rate": lesson_rate,
            "submitted_assignments": submissions_count,
            "total_assignments": assignments_count,
            "passed_quizzes": passed_attempts_count,
            "total_quizzes": quizzes_count,
            "overall_completion_rate": overall_rate
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
