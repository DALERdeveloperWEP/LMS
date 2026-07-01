from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid


class UserManager(BaseUserManager):
    """Custom manager for User model where email is the unique identifier."""
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model removing username and using email as the identifier."""
    username = None
    email = models.EmailField(unique=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []


class TenantManager(models.Manager):
    """Manager that automatically filters querysets by the request's tenant ID."""
    def get_queryset(self):
        from lms.middleware import get_current_tenant
        queryset = super().get_queryset()
        tenant_id = get_current_tenant()
        if tenant_id:
            return queryset.filter(tenant_id=tenant_id)
        return queryset


class TenantModel(models.Model):
    """Abstract model class implementing multi-tenancy support."""
    tenant_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)

    objects = TenantManager()
    unfiltered_objects = models.Manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from lms.middleware import get_current_tenant
        # Auto-inject current tenant_id if not manually specified
        if not self.tenant_id:
            self.tenant_id = get_current_tenant()
        super().save(*args, **kwargs)


class Module(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.UUIDField(db_index=True) # UUID of course from Academic service
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField()
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.title} (Order: {self.order})"


class Lesson(TenantModel):
    CONTENT_TYPES = [
        ('video', 'Video'),
        ('text', 'Text'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField()
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES)
    media_ref = models.UUIDField(blank=True, null=True) # Nullable video asset ref
    content = models.TextField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.title} ({self.content_type})"


class Assignment(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=255)
    description = models.TextField()
    due_date = models.DateTimeField()
    max_score = models.PositiveIntegerField(default=100)

    def __str__(self):
        return self.title


class Submission(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.UUIDField(db_index=True) # UUID of student from Academic service
    content = models.TextField()
    file_ref = models.UUIDField(blank=True, null=True) # Nullable file asset ref
    score = models.PositiveIntegerField(blank=True, null=True)
    feedback = models.TextField(blank=True, null=True)
    graded_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Submission by {self.student} for {self.assignment.title}"


class Quiz(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='quizzes')
    title = models.CharField(max_length=255)
    pass_score = models.PositiveIntegerField(default=60)
    time_limit_minutes = models.PositiveIntegerField()

    def __str__(self):
        return self.title


class Question(TenantModel):
    QUESTION_TYPES = [
        ('single', 'Single Choice'),
        ('multiple', 'Multiple Choice'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    type = models.CharField(max_length=10, choices=QUESTION_TYPES)
    options = models.JSONField() # options array e.g., ["go", "goes", "going"]
    correct_answer = models.JSONField() # String or array of strings matching option values
    score = models.PositiveIntegerField(default=10)

    def __str__(self):
        return f"Question for {self.quiz.title} ({self.type})"


class Attempt(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    student = models.UUIDField(db_index=True) # Student UUID
    answers = models.JSONField() # Submitted answers list: [{"question": "id", "answer": "goes"}]
    score = models.PositiveIntegerField(default=0)
    passed = models.BooleanField(default=False)
    attempted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attempt of {self.quiz.title} by {self.student} (Score: {self.score})"


class Certificate(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.UUIDField(db_index=True) # Student UUID
    course = models.UUIDField(db_index=True) # Course UUID
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Certificate for student {self.student} in course {self.course}"
