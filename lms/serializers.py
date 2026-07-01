from rest_framework import serializers
from lms.models import (
    Module, Lesson, Assignment, Submission, Quiz, Question, Attempt, Certificate
)


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ['id', 'course', 'title', 'order', 'description', 'tenant_id']
        read_only_fields = ['tenant_id']


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ['id', 'module', 'title', 'order', 'content_type', 'media_ref', 'content', 'tenant_id']
        read_only_fields = ['tenant_id']


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = ['id', 'module', 'title', 'description', 'due_date', 'max_score', 'tenant_id']
        read_only_fields = ['tenant_id']


class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = ['id', 'assignment', 'student', 'content', 'file_ref', 'score', 'feedback', 'graded_at', 'tenant_id']
        read_only_fields = ['tenant_id', 'graded_at']


class QuizSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = ['id', 'module', 'title', 'pass_score', 'time_limit_minutes', 'tenant_id']
        read_only_fields = ['tenant_id']


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ['id', 'quiz', 'text', 'type', 'options', 'correct_answer', 'score', 'tenant_id']
        read_only_fields = ['tenant_id']

    def validate(self, attrs):
        # Validate options and correct answers structure
        q_type = attrs.get('type')
        options = attrs.get('options')
        correct_answer = attrs.get('correct_answer')

        if not isinstance(options, list):
            raise serializers.ValidationError({"options": "Options must be a list of strings."})

        if q_type == 'single':
            if not isinstance(correct_answer, str):
                raise serializers.ValidationError({"correct_answer": "Correct answer must be a string for single choice question."})
            if correct_answer not in options:
                raise serializers.ValidationError({"correct_answer": "Correct answer must be one of the options."})
        elif q_type == 'multiple':
            if not isinstance(correct_answer, list):
                raise serializers.ValidationError({"correct_answer": "Correct answer must be a list of strings for multiple choice question."})
            for ans in correct_answer:
                if ans not in options:
                    raise serializers.ValidationError({"correct_answer": f"Answer '{ans}' is not in options."})
        
        return attrs


class AttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attempt
        fields = ['id', 'quiz', 'student', 'answers', 'score', 'passed', 'attempted_at', 'tenant_id']
        read_only_fields = ['score', 'passed', 'attempted_at', 'tenant_id']

    def validate_answers(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Answers must be a list of dicts: [{'question': 'uuid', 'answer': 'value'}]")
        for item in value:
            if 'question' not in item or 'answer' not in item:
                raise serializers.ValidationError("Each answer item must contain 'question' and 'answer' keys.")
        return value


class CertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certificate
        fields = ['id', 'student', 'course', 'issued_at', 'tenant_id']
        read_only_fields = ['issued_at', 'tenant_id']
