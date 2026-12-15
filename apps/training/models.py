from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models, transaction
from django.db.models.functions import Coalesce
from django.dispatch import receiver
from django.utils import timezone

from apps.core.models import DisplayModel, SlugModel, TimeStampedModel
from apps.core.storage import private_storage
from apps.core.uploads import random_name
from apps.core.validators import MaxFileSizeValidator, phone_validator
from apps.payments.mixins import PayableMixin


class ClassMode(models.TextChoices):
    ONLINE = "online", "Online"
    CLASSROOM = "classroom", "Classroom"


# ---------- Courses ----------


class CourseCategory(DisplayModel, SlugModel):
    """A group of courses. Example: Programming, Data, Cloud."""

    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    class Meta(DisplayModel.Meta):
        verbose_name_plural = "Course categories"


class Course(DisplayModel, SlugModel):
    """A course we teach. Example: Python Full Stack."""

    class Mode(models.TextChoices):
        ONLINE = "online", "Online"
        CLASSROOM = "classroom", "Classroom"
        BOTH = "both", "Online and Classroom"

    category = models.ForeignKey(
        CourseCategory, on_delete=models.PROTECT, related_name="courses"
    )
    short_description = models.CharField(
        max_length=250, blank=True, help_text="Shows on the course card."
    )
    description = models.TextField(blank=True, help_text="Shows on the course page.")
    image = models.ImageField(
        upload_to="courses/", blank=True, validators=[MaxFileSizeValidator(2)]
    )
    duration = models.CharField(max_length=50, help_text="Example: 6 months")
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.BOTH)
    fee = models.DecimalField(
        "Fee (₹)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Normal fee. A batch can have a different fee.",
    )
    syllabus_pdf = models.FileField(
        "Syllabus PDF",
        upload_to="syllabus/",
        blank=True,
        validators=[FileExtensionValidator(["pdf"]), MaxFileSizeValidator(5)],
    )
    is_featured = models.BooleanField(
        default=False, help_text="Tick to show it on the home page."
    )

    class Meta(DisplayModel.Meta):
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fee__gte=0),
                name="course_fee_not_negative",
                violation_error_message="Fee cannot be less than 0.",
            )
        ]


class CourseModule(DisplayModel):
    """One part of the course syllabus."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=200)
    topics = models.TextField(blank=True, help_text="Write one topic on each line.")

    def __str__(self):
        return self.title


class TrainingService(DisplayModel, SlugModel):
    """A training service. Example: Corporate Training, Mock Interviews."""

    short_description = models.CharField(max_length=250, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="training/", blank=True, validators=[MaxFileSizeValidator(2)]
    )
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    class Meta(DisplayModel.Meta):
        pass


# ---------- Batches ----------


class BatchQuerySet(models.QuerySet):
    def with_seats(self):
        """Adds seats_taken. Cancelled students are not counted."""
        return self.annotate(
            seats_taken=models.Count(
                "enrollments", filter=~models.Q(enrollments__status="cancelled")
            )
        )


class Batch(TimeStampedModel):
    """A group of students who learn one course together."""

    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        ONGOING = "ongoing", "Ongoing"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="batches")
    trainer = models.ForeignKey(
        "accounts.TrainerProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches",
    )
    name = models.CharField(max_length=100, help_text="Example: Jan 2027 Morning")
    mode = models.CharField(max_length=10, choices=ClassMode.choices)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    days = models.CharField(max_length=100, help_text="Example: Monday to Friday")
    location = models.CharField(
        max_length=200, blank=True, help_text="Room or address, for classroom batches."
    )
    meeting_link = models.URLField(blank=True, help_text="For online batches.")
    capacity = models.PositiveSmallIntegerField(
        "Total seats", default=30, validators=[MinValueValidator(1)]
    )
    fee = models.DecimalField(
        "Batch fee (₹)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Leave empty to use the course fee.",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.UPCOMING, db_index=True
    )

    objects = BatchQuerySet.as_manager()

    class Meta:
        ordering = ["-start_date", "start_time"]
        verbose_name_plural = "Batches"
        constraints = [
            models.UniqueConstraint(
                fields=["course", "name"],
                name="unique_batch_name_per_course",
                violation_error_message="This course already has a batch with this name.",
            ),
            models.CheckConstraint(
                condition=models.Q(end_date__isnull=True)
                | models.Q(end_date__gte=models.F("start_date")),
                name="batch_date_range",
                violation_error_message="End date cannot be before start date.",
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="batch_time_range",
                violation_error_message="End time must be after start time.",
            ),
            models.CheckConstraint(
                condition=models.Q(capacity__gte=1),
                name="batch_capacity_at_least_1",
                violation_error_message="Total seats must be 1 or more.",
            ),
            models.CheckConstraint(
                condition=models.Q(fee__isnull=True) | models.Q(fee__gte=0),
                name="batch_fee_not_negative",
                violation_error_message="Fee cannot be less than 0.",
            ),
        ]

    def __str__(self):
        return f"{self.course} - {self.name}"

    def clean(self):
        super().clean()
        if (
            self.course_id
            and self.mode
            and self.course.mode not in (Course.Mode.BOTH, self.mode)
        ):
            raise ValidationError(
                {"mode": f"This course is only {self.course.get_mode_display()}."}
            )

    @property
    def current_fee(self):
        """Batch fee if admin gave one, or else the course fee."""
        return self.course.fee if self.fee is None else self.fee

    @property
    def seats_left(self):
        return max(self.capacity - self.enrollments.holding_seat().count(), 0)

    @property
    def is_full(self):
        return self.seats_left == 0


# ---------- Students join ----------


class DemoBooking(TimeStampedModel):
    """A visitor asks for a free demo class. Login is not needed."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        SCHEDULED = "scheduled", "Scheduled"
        ATTENDED = "attended", "Attended"
        MISSED = "missed", "Missed"
        CANCELLED = "cancelled", "Cancelled"

    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name="demo_bookings"
    )
    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="demo_bookings",
        help_text="Filled only if the person was logged in.",
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=16, validators=[phone_validator])
    preferred_mode = models.CharField(
        max_length=10, choices=ClassMode.choices, default=ClassMode.ONLINE
    )
    preferred_date = models.DateField(null=True, blank=True)
    message = models.TextField(blank=True, max_length=1000)

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.NEW, db_index=True
    )
    scheduled_at = models.DateTimeField(
        null=True, blank=True, help_text="Final demo date and time, set by admin."
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.course}"


class EnrollmentQuerySet(models.QuerySet):
    def holding_seat(self):
        """Every enrolment uses a seat, except cancelled ones."""
        return self.exclude(status=Enrollment.Status.CANCELLED)

    def with_money(self):
        """Adds paid_sum and left_sum in one query."""
        return self.annotate(
            paid_sum=Coalesce(
                models.Sum(
                    "payments__amount", filter=models.Q(payments__status="paid")
                ),
                models.Value(Decimal("0")),
            )
        ).annotate(
            left_sum=models.F("fee") - models.F("discount") - models.F("paid_sum")
        )


class Enrollment(PayableMixin, TimeStampedModel):
    """A student joins a batch."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    # Only these students can open the classes and videos of the batch.
    CAN_SEE_CLASSES = [Status.ACTIVE, Status.COMPLETED]

    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    batch = models.ForeignKey(
        Batch, on_delete=models.PROTECT, related_name="enrollments"
    )
    fee = models.DecimalField(
        "Fee (₹)",
        max_digits=10,
        decimal_places=2,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Leave empty to copy it from the batch.",
    )
    discount = models.DecimalField(
        "Discount (₹)",
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    completed_on = models.DateField(null=True, blank=True)
    certificate_number = models.CharField(
        max_length=50, null=True, blank=True, unique=True
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    objects = EnrollmentQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "batch"],
                condition=~models.Q(status="cancelled"),
                name="one_enrollment_per_student_per_batch",
                violation_error_message="This student is already in this batch.",
            ),
            models.CheckConstraint(
                condition=models.Q(discount__gte=0)
                & models.Q(discount__lte=models.F("fee")),
                name="enrollment_discount_range",
                violation_error_message="Discount cannot be more than the fee.",
            ),
        ]

    def __str__(self):
        return f"{self.student} - {self.batch}"

    def _copy_fee(self):
        """Save the fee of today. Later fee changes will not affect this student."""
        if self.fee is None and self.batch_id:
            self.fee = self.batch.current_fee

    def clean(self):
        super().clean()
        self._copy_fee()
        if self.batch_id and self.status != self.Status.CANCELLED:
            others = self.batch.enrollments.holding_seat()
            already_has_seat = others.filter(pk=self.pk).exists()
            if not already_has_seat and self.batch.is_full:
                raise ValidationError({"batch": "This batch is full."})

    def save(self, *args, **kwargs):
        self._copy_fee()
        super().save(*args, **kwargs)

    @property
    def total_fee(self):
        """What the student must pay after discount."""
        return self.fee - self.discount


# ---------- Classes and videos ----------


def class_video_path(instance, filename):
    return random_name("class_videos", filename)


def class_notes_path(instance, filename):
    return random_name("class_notes", filename)


class ClassSessionQuerySet(models.QuerySet):
    def with_counts(self):
        """Adds present_count and watched_count, without more queries."""
        now_in_batch = models.Q(
            records__enrollment__status__in=Enrollment.CAN_SEE_CLASSES
        )
        return self.annotate(
            present_count=models.Count(
                "records",
                filter=now_in_batch & models.Q(records__attendance="present"),
            ),
            watched_count=models.Count(
                "records",
                filter=now_in_batch & models.Q(records__watched_at__isnull=False),
            ),
        )


class ClassSession(TimeStampedModel):
    """One class that the trainer taught. The video is for students who missed it."""

    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="classes")
    title = models.CharField(max_length=150, help_text="Example: Python loops")
    class_date = models.DateField(default=timezone.localdate)
    topics = models.TextField(
        "What was taught", help_text="Write one topic on each line."
    )
    video_file = models.FileField(
        "Class video",
        upload_to=class_video_path,
        storage=private_storage,
        blank=True,
        validators=[
            FileExtensionValidator(["mp4", "m4v", "webm"]),
            MaxFileSizeValidator(500),
        ],
        help_text="MP4 or WebM, up to 500 MB. You can add it later.",
    )
    video_link = models.URLField(
        blank=True,
        help_text="For a video on YouTube or Google Drive. Use this or a file. "
        "We cannot protect a link: students can copy and share it.",
    )
    notes_file = models.FileField(
        "Class notes",
        upload_to=class_notes_path,
        storage=private_storage,
        blank=True,
        validators=[
            FileExtensionValidator(["pdf", "doc", "docx", "ppt", "pptx", "zip"]),
            MaxFileSizeValidator(20),
        ],
        help_text="Optional. PDF, Word, PowerPoint or ZIP, up to 20 MB.",
    )

    objects = ClassSessionQuerySet.as_manager()

    class Meta:
        ordering = ["-class_date", "-id"]
        verbose_name = "Class"
        verbose_name_plural = "Classes"

    def __str__(self):
        return self.title

    @property
    def has_video(self):
        return bool(self.video_file or self.video_link)

    def clean(self):
        super().clean()
        if self.class_date and self.class_date > timezone.localdate():
            raise ValidationError({"class_date": "Add a class after you teach it."})
        if self.video_file and self.video_link:
            raise ValidationError({"video_link": "Use a file or a link, not both."})

    def save(self, *args, **kwargs):
        old = type(self).objects.filter(pk=self.pk).first() if self.pk else None
        super().save(*args, **kwargs)
        if not old:
            return
        if old.batch_id != self.batch_id:
            self.records.all().delete()  # they are for students of the old batch
        new_video = (self.video_file.name, self.video_link)
        if (old.video_file.name, old.video_link) != new_video:
            # It is a new video, so nobody watched it yet.
            self.records.update(started_at=None, watched_at=None, watched_parts=[])
        for field in ("video_file", "notes_file"):
            if getattr(old, field).name != getattr(self, field).name:
                delete_file_later(getattr(old, field))


def delete_file_later(file):
    """Remove an old file from the disk, only after the database is saved."""
    if file:
        transaction.on_commit(lambda: file.storage.delete(file.name))


@receiver(models.signals.post_delete, sender=ClassSession)
def delete_class_files(sender, instance, **kwargs):
    """A signal, because deleting many rows together does not call delete()."""
    delete_file_later(instance.video_file)
    delete_file_later(instance.notes_file)


class ClassRecord(TimeStampedModel):
    """One student in one class: did they come, and did they watch the video?"""

    PARTS = 20  # the video is checked in 20 equal parts, 5% each
    PARTS_NEEDED = 18  # 90% is enough, because many people skip the end

    class Attendance(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Missed"

    class_session = models.ForeignKey(
        ClassSession, on_delete=models.CASCADE, related_name="records"
    )
    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name="class_records"
    )
    attendance = models.CharField(
        max_length=10, choices=Attendance.choices, blank=True
    )
    started_at = models.DateTimeField(null=True, blank=True)
    watched_at = models.DateTimeField(null=True, blank=True)
    watched_parts = models.JSONField(default=list, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["class_session", "enrollment"],
                name="one_record_per_student_per_class",
            )
        ]

    def __str__(self):
        return f"{self.enrollment.student} - {self.class_session}"

    @property
    def percent(self):
        return len(self.watched_parts) * 100 // self.PARTS

    def add_parts(self, parts):
        """Save the parts that the student played now."""
        self.started_at = self.started_at or timezone.now()
        self.watched_parts = sorted({*self.watched_parts, *parts})
        if len(self.watched_parts) >= self.PARTS_NEEDED and not self.watched_at:
            self.watched_at = timezone.now()
        self.save()
