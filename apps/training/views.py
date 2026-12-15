"""Course pages for students, and batch pages for trainers."""
from django.core.exceptions import ValidationError
from django.db.models import Count, Max
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils.functional import cached_property

from apps.accounts.portal import PortalAction, PortalPage, StudentMixin, TrainerMixin
from apps.core.display import link, show_badge, show_day, table
from apps.core.utils import rupees
from apps.payments import online
from apps.payments.display import payments_table

from .display import classes_table, my_records
from .models import Batch, ClassRecord, ClassSession, Enrollment


def batch_time(batch):
    start, end = batch.start_time, batch.end_time
    return f"{batch.days}, {start:%I:%M %p} to {end:%I:%M %p}"


def open_batches():
    """Batches that a student can join now. Admin must give a fee first."""
    return (
        Batch.objects.filter(status=Batch.Status.UPCOMING, course__is_active=True)
        .exclude(fee__isnull=True, course__fee=0)
        .select_related("course")
    )


# ---------- Student: join a batch ----------


class StudentBatchesView(StudentMixin, PortalPage):
    menu = "training:student_batches"

    def get_page(self):
        joined = self.student.enrollments.holding_seat().values("batch")
        batches = open_batches().exclude(pk__in=joined).with_seats()
        return {
            "title": "Join a batch",
            "about": "New batches that start soon. Open one to see the details.",
            "related": [
                table(
                    "Batches",
                    ["Batch", "Mode", "Starts", "Fee", "Seats left"],
                    [
                        (
                            reverse("training:student_batch", args=[batch.pk]),
                            [
                                batch,
                                batch.get_mode_display(),
                                show_day(batch.start_date),
                                rupees(batch.current_fee),
                                max(batch.capacity - batch.seats_taken, 0) or "Full",
                            ],
                        )
                        for batch in batches
                    ],
                    empty="There are no new batches now. Please check again later.",
                )
            ],
        }


class StudentBatchView(StudentMixin, PortalPage):
    menu = "training:student_batches"

    def get_page(self):
        batch = get_object_or_404(open_batches(), pk=self.kwargs["pk"])
        course = batch.course
        joined = self.student.enrollments.holding_seat().filter(batch=batch).exists()
        page = {
            "title": str(batch),
            "about": course.short_description,
            "back": ("Back to batches", reverse("training:student_batches")),
            "summary": [
                ("Fee", rupees(batch.current_fee)),
                ("Duration", course.duration),
                ("Mode", batch.get_mode_display()),
                ("Starts", show_day(batch.start_date)),
                ("Time", batch_time(batch)),
                ("Seats left", batch.seats_left),
            ],
            "related": [
                table(
                    "What you will learn",
                    ["Module", "Topics"],
                    [
                        ("", [module.title, ", ".join(module.topics.splitlines())])
                        for module in course.modules.active()
                    ],
                    empty="Ask our team for the syllabus.",
                )
            ],
        }
        if course.syllabus_pdf:
            page["summary"].append(
                ("Syllabus", link(course.syllabus_pdf.url, "Open PDF"))
            )
        if joined:
            page["notice"] = (
                "You already joined this batch.",
                "My courses",
                reverse("training:student_enrollments"),
            )
        elif not batch.is_full:
            page["buttons"] = [
                ("Join this batch", reverse("training:student_join", args=[batch.pk]), "")
            ]
        return page


class StudentJoinView(StudentMixin, PortalAction):
    next_url = reverse_lazy("training:student_enrollments")

    def run(self):
        # Lock the batch. Two students cannot take the last seat together.
        batch = (
            open_batches()
            .select_for_update(of=("self",))
            .filter(pk=self.kwargs["pk"])
            .first()
        )
        if not batch:
            raise ValidationError("You cannot join this batch now.")
        if self.student.enrollments.holding_seat().filter(batch=batch).exists():
            raise ValidationError("You are already in this batch.")
        enrollment = Enrollment(student=self.student, batch=batch)
        enrollment.full_clean()
        enrollment.save()
        return f"You joined {batch}. Our team will contact you about the fee."


# ---------- Student: my courses ----------


class StudentEnrollmentsView(StudentMixin, PortalPage):
    menu = "training:student_enrollments"

    def get_page(self):
        enrollments = self.student.enrollments.select_related("batch__course")
        return {
            "title": "My courses",
            "button": ("Join a batch", reverse("training:student_batches")),
            "related": [
                table(
                    "Courses",
                    ["Batch", "Starts", "Total", "Paid", "Balance", "Status"],
                    [
                        (
                            reverse("training:student_enrollment", args=[item.pk]),
                            [
                                item.batch,
                                show_day(item.batch.start_date),
                                rupees(item.total_fee),
                                rupees(item.paid_sum),
                                rupees(item.left_sum),
                                show_badge(item),
                            ],
                        )
                        for item in enrollments.with_money()
                    ],
                    empty="You have not joined a course yet.",
                )
            ],
        }


class StudentEnrollmentView(StudentMixin, PortalPage):
    menu = "training:student_enrollments"

    def get_page(self):
        enrollment = get_object_or_404(
            self.student.enrollments.select_related(
                "batch__course", "batch__trainer__user"
            ),
            pk=self.kwargs["pk"],
        )
        batch = enrollment.batch
        summary = [
            ("Status", show_badge(enrollment)),
            ("Trainer", batch.trainer or "Not added yet"),
            ("Starts", show_day(batch.start_date)),
            ("Time", batch_time(batch)),
            ("Total fee", rupees(enrollment.total_fee)),
            ("Paid", rupees(enrollment.paid_amount)),
            ("Balance", rupees(enrollment.balance)),
        ]
        # Class details are only for students that our team confirmed.
        if enrollment.status == Enrollment.Status.ACTIVE:
            if batch.meeting_link:
                summary.append(("Class link", link(batch.meeting_link, "Open class")))
            if batch.location:
                summary.append(("Place", batch.location))
        if enrollment.certificate_number:
            summary.append(("Certificate number", enrollment.certificate_number))
        page = {
            "title": str(batch),
            "back": ("Back to my courses", reverse("training:student_enrollments")),
            "summary": summary,
            "related": [payments_table(enrollment.payments.all())],
        }
        if enrollment.status in Enrollment.CAN_SEE_CLASSES:
            classes = classes_table(batch.classes.all(), my_records(self.student))
            page["related"].insert(0, classes)
        if enrollment.status == Enrollment.Status.PENDING:
            page["notice"] = ("Our team will confirm your seat soon.", "", "")
        if online.can_pay(enrollment):
            url = reverse("payments:pay_course", args=[enrollment.pk])
            page["button"] = ("Pay online", url)
        return page


# ---------- Trainer ----------


class TrainerHomeView(TrainerMixin, PortalPage):
    """What the trainer must do now. Only batches that are not finished."""

    menu = "training:trainer_home"
    SHOW = 10  # rows in one table

    def get_page(self):
        batches = (
            self.trainer.batches.filter(
                status__in=[Batch.Status.UPCOMING, Batch.Status.ONGOING]
            )
            .select_related("course")
            .with_seats()
        )
        confirmed = Enrollment.objects.filter(
            batch__in=batches.values("pk"), status=Enrollment.Status.ACTIVE
        )
        classes = ClassSession.objects.filter(
            batch__in=batches.values("pk")
        ).select_related("batch__course")
        no_video = classes.filter(video_file="", video_link="")
        # A class without students has nobody to mark.
        marked = ClassRecord.objects.exclude(attendance="").values("class_session")
        not_marked = classes.filter(batch__in=confirmed.values("batch")).exclude(
            pk__in=marked
        )
        need_help = (
            confirmed.filter(
                class_records__attendance=ClassRecord.Attendance.ABSENT,
                class_records__watched_at__isnull=True,
            )
            .annotate(
                missed=Count("class_records"),
                last_missed=Max("class_records__class_session__class_date"),
            )
            .select_related("student__user", "batch__course")
            .order_by("-missed", "-last_missed", "pk")
        )
        page = {
            "title": f"Hello, {self.request.user.first_name or 'trainer'}",
            "summary": [
                ("Batches now", len(batches)),
                ("Confirmed students", confirmed.values("student").distinct().count()),
                ("Classes without a video", no_video.count()),
                ("Classes without attendance", not_marked.count()),
                ("Students who need help", need_help.count()),
            ],
            "related": [
                table(
                    "Mark attendance",
                    ["Class", "Batch", "Date"],
                    self.class_rows("training:trainer_attendance", not_marked),
                    empty="Very good. Attendance is marked for every class.",
                ),
                table(
                    "Add the video",
                    ["Class", "Batch", "Date"],
                    self.class_rows("training:trainer_class_edit", no_video),
                    empty="Very good. Every class has a video.",
                ),
                table(
                    "Students who need help",
                    ["Student", "Phone", "Batch", "Missed and not watched", "Last missed"],
                    [
                        (
                            reverse("training:trainer_batch", args=[item.batch_id]),
                            [
                                item.student,
                                item.student.user.phone or "-",
                                item.batch,
                                item.missed,
                                show_day(item.last_missed),
                            ],
                        )
                        for item in need_help[: self.SHOW]
                    ],
                    empty="Very good. Nobody missed a class without watching the video.",
                ),
                batches_table("My batches now", batches),
            ],
        }
        return page

    def class_rows(self, url_name, classes):
        return [
            (
                reverse(url_name, args=[item.pk]),
                [item.title, item.batch, show_day(item.class_date)],
            )
            for item in classes[: self.SHOW]
        ]


def batches_table(title, batches):
    return table(
        title,
        ["Batch", "Starts", "Time", "Students", "Status"],
        [
            (
                reverse("training:trainer_batch", args=[batch.pk]),
                [
                    batch,
                    show_day(batch.start_date),
                    batch_time(batch),
                    batch.seats_taken,
                    show_badge(batch),
                ],
            )
            for batch in batches
        ],
        empty="Our team has not given you a batch yet.",
    )


class TrainerBatchesView(TrainerMixin, PortalPage):
    menu = "training:trainer_batches"

    def get_page(self):
        batches = self.trainer.batches.select_related("course").with_seats()
        return {
            "title": "My batches",
            "related": [batches_table("Batches", batches)],
        }


class TrainerBatchView(TrainerMixin, PortalPage):
    menu = "training:trainer_batches"

    @cached_property
    def batch(self):
        batch = (
            self.trainer.batches.select_related("course")
            .filter(pk=self.kwargs["pk"])
            .first()
        )
        if not batch:
            raise Http404
        return batch

    def get_page(self):
        batch = self.batch
        # Trainers do not see fees and payments.
        enrollments = batch.enrollments.holding_seat().select_related("student__user")
        summary = [
            ("Status", show_badge(batch)),
            ("Mode", batch.get_mode_display()),
            ("Starts", show_day(batch.start_date)),
            ("Ends", show_day(batch.end_date)),
            ("Time", batch_time(batch)),
        ]
        if batch.meeting_link:
            summary.append(("Class link", link(batch.meeting_link, "Open class")))
        if batch.location:
            summary.append(("Place", batch.location))
        add_class = reverse("training:trainer_class_add", args=[batch.pk])
        return {
            "title": str(batch),
            "button": ("Add a class", add_class),
            "back": ("Back to my batches", reverse("training:trainer_batches")),
            "summary": summary,
            "related": [
                table(
                    "Classes",
                    ["Class", "Date", "Came", "Video", "Watched"],
                    [
                        (
                            reverse("training:trainer_class", args=[item.pk]),
                            [
                                item.title,
                                show_day(item.class_date),
                                item.present_count,
                                "Yes" if item.has_video else "No video yet",
                                item.watched_count,
                            ],
                        )
                        for item in batch.classes.with_counts()
                    ],
                    empty="No classes yet. Add each class after you teach it.",
                ),
                table(
                    "Students",
                    ["Name", "Phone", "Email", "Status"],
                    [
                        (
                            "",
                            [
                                item.student,
                                item.student.user.phone,
                                item.student.user.email,
                                show_badge(item),
                            ],
                        )
                        for item in enrollments
                    ],
                    empty="No students yet.",
                ),
                table(
                    "Syllabus",
                    ["Module", "Topics"],
                    [
                        ("", [module.title, ", ".join(module.topics.splitlines())])
                        for module in batch.course.modules.active()
                    ],
                    empty="The syllabus is not added yet.",
                ),
            ],
        }
