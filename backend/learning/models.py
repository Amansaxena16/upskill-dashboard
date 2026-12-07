"""Upskill data model. See docs/SCHEMA.md for the reasoning.

Only facts are stored here. Percent, earned skills, eligibility and
at-risk status are computed in learning/rules.py.
"""

from django.db import models
from django.db.models import F, Q


# ---------------------------------------------------------------- shared catalog

# a skill that student will get like react or sql
class Skill(models.Model):
    slug = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        db_table = "skill"
        ordering = ["slug"]

    def __str__(self):
        return self.slug

# course is what you take to learn it and with a title and its number of lessons
class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    total_lessons = models.PositiveIntegerField()
    skills = models.ManyToManyField(Skill, through="CourseSkill", related_name="courses")
    prerequisites = models.ManyToManyField(
        "self",
        through="CoursePrerequisite",
        through_fields=("course", "prerequisite"),
        symmetrical=False,
        related_name="unlocks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "course"
        ordering = ["code"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_lessons__gt=0), name="course_total_lessons_positive"
            ),
        ]

    def __str__(self):
        return self.title

# which course skill student will learn 
class CourseSkill(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)

    class Meta:
        db_table = "course_skill"
        constraints = [
            models.UniqueConstraint(fields=["course", "skill"], name="course_skill_unique"),
        ]

# which course must be finished before starting another course
class CoursePrerequisite(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="+")
    prerequisite = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "course_prerequisite"
        constraints = [
            models.UniqueConstraint(
                fields=["course", "prerequisite"], name="course_prerequisite_unique"
            ),
            models.CheckConstraint(
                condition=~Q(course=F("prerequisite")), name="course_prerequisite_not_self"
            ),
        ]


# ---------------------------------------------------------------- per center

# a training branch like center - A
class Center(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")

    class Meta:
        db_table = "center"
        ordering = ["code"]

    def __str__(self):
        return self.name

# a coach or admin to belongs to the center
class Coach(models.Model):
    center = models.ForeignKey(Center, on_delete=models.PROTECT, related_name="coaches")
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    class Meta:
        db_table = "coach"
        ordering = ["name"]

    def __str__(self):
        return self.name


class StudentQuerySet(models.QuerySet):
    def in_center(self, center_id):
        """Learners whose *current* membership is in this center. Every coach-facing
        query must start here: it is the only place center scoping happens."""
        return self.filter(
            memberships__center_id=center_id, memberships__ended_at__isnull=True
        )


class Student(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True, null=True, blank=True)
    goals = models.ManyToManyField(Skill, through="StudentGoal", related_name="goal_of")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StudentQuerySet.as_manager()

    class Meta:
        db_table = "student"
        ordering = ["name"]

    def __str__(self):
        return self.name


class CenterMembership(models.Model):
    """A learner's stay at a center. ended_at NULL = current. Moving centers ends
    the current row and inserts a new one, so history is kept."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="memberships")
    center = models.ForeignKey(Center, on_delete=models.PROTECT, related_name="memberships")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "center_membership"
        ordering = ["started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student"],
                condition=Q(ended_at__isnull=True),
                name="one_current_center_per_student",
            ),
            models.CheckConstraint(
                condition=Q(ended_at__isnull=True) | Q(ended_at__gt=F("started_at")),
                name="membership_ends_after_start",
            ),
        ]


# ---------------------------------------------------------------- per learner


class StudentGoal(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "student_goal"
        constraints = [
            models.UniqueConstraint(fields=["student", "skill"], name="student_goal_unique"),
        ]


class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="enrollments")
    enrolled_at = models.DateTimeField()
    completed_lessons = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "enrollment"
        ordering = ["enrolled_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "course"], name="enrollment_unique"),
            models.CheckConstraint(
                condition=Q(completed_lessons__gte=0), name="enrollment_lessons_non_negative"
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.completed_lessons > self.course.total_lessons:
            raise ValidationError("completed_lessons cannot exceed the course's total_lessons")


class ActivityEvent(models.Model):
    class Kind(models.TextChoices):
        LESSON = "lesson", "Lesson activity"
        SEED = "seed", "Imported last-active timestamp"

    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="events")
    occurred_at = models.DateTimeField()
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.LESSON)

    class Meta:
        db_table = "activity_event"
        ordering = ["occurred_at"]
        indexes = [models.Index(fields=["enrollment", "occurred_at"], name="activity_enroll_time")]


# ---------------------------------------------------------------- coach follow-ups (add-on)


class CoachNote(models.Model):
    """A coach's follow-up on a learner ("Messaged Rohan, restarting Monday").
    Notes belong to the learner, so they move with them; the author's coach row
    (and through it, the center) records who wrote it and where."""

    MAX_LENGTH = 500

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="notes")
    coach = models.ForeignKey(Coach, on_delete=models.PROTECT, related_name="notes")
    body = models.TextField(max_length=MAX_LENGTH)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "coach_note"
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["student", "-created_at"], name="note_student_time")]
        constraints = [
            models.CheckConstraint(
                condition=~Q(body=""), name="coach_note_body_not_empty"
            ),
        ]
