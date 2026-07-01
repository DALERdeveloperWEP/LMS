from django.test import TestCase
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from django.utils import timezone
from lms.models import Module, Quiz, Question, Attempt, Assignment, Submission
from lms.middleware import set_current_tenant
from lms.grading import grade_quiz_attempt

User = get_user_model()


class LMSCoreTests(TestCase):
    def setUp(self):
        # Create standard admin user
        self.user = User.objects.create_superuser(
            email='admin@center.uz',
            password='changeme'
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_custom_user_creation(self):
        """Verify user is created with email as unique identifier."""
        self.assertEqual(self.user.email, 'admin@center.uz')
        self.assertTrue(self.user.is_superuser)

    def test_tenant_isolation(self):
        """Verify dynamic database query filtering based on Tenant ID."""
        # Set tenant A and create module
        set_current_tenant("tenant-A")
        module_a = Module.objects.create(
            course="00000000-0000-0000-0000-000000000001",
            title="Module A",
            order=1
        )
        
        # Set tenant B and create module
        set_current_tenant("tenant-B")
        module_b = Module.objects.create(
            course="00000000-0000-0000-0000-000000000001",
            title="Module B",
            order=2
        )
        
        # Verify query scoping for tenant A
        set_current_tenant("tenant-A")
        self.assertEqual(Module.objects.count(), 1)
        self.assertEqual(Module.objects.first().title, "Module A")
        
        # Verify query scoping for tenant B
        set_current_tenant("tenant-B")
        self.assertEqual(Module.objects.count(), 1)
        self.assertEqual(Module.objects.first().title, "Module B")
        
        # Verify clear context (returns everything)
        set_current_tenant(None)
        self.assertEqual(Module.objects.count(), 2)

    def test_quiz_auto_grading(self):
        """Verify scoring engine for single and multiple-choice questions."""
        set_current_tenant("tenant-A")
        module = Module.objects.create(
            course="00000000-0000-0000-0000-000000000001",
            title="Module Test",
            order=1
        )
        quiz = Quiz.objects.create(
            module=module,
            title="Grammar Quiz",
            pass_score=15,
            time_limit_minutes=10
        )
        
        # Question 1: Single choice (10 pts)
        q1 = Question.objects.create(
            quiz=quiz,
            text="Choose singular form.",
            type="single",
            options=["cats", "cat", "dogs"],
            correct_answer="cat",
            score=10
        )
        
        # Question 2: Multiple choice (10 pts)
        q2 = Question.objects.create(
            quiz=quiz,
            text="Choose plural forms.",
            type="multiple",
            options=["cats", "cat", "dogs"],
            correct_answer=["cats", "dogs"],
            score=10
        )
        
        # Scenario A: All correct answers
        submissions = [
            {"question": str(q1.id), "answer": "cat"},
            {"question": str(q2.id), "answer": ["cats", "dogs"]}
        ]
        score, passed = grade_quiz_attempt(quiz, submissions)
        self.assertEqual(score, 20)
        self.assertTrue(passed)
        
        # Scenario B: Partial correct (multiple-choice incorrect, single correct)
        submissions = [
            {"question": str(q1.id), "answer": "cat"},
            {"question": str(q2.id), "answer": ["cats"]}
        ]
        score, passed = grade_quiz_attempt(quiz, submissions)
        self.assertEqual(score, 10)
        self.assertFalse(passed)  # Needs 15 to pass
        
        set_current_tenant(None)
