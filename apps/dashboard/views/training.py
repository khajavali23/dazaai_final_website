"""Training Institute: categories, courses, batches, demos, enrolments, services."""
from django.db import transaction
from django.db.models import Count

from apps.accounts.models import StudentProfile
from apps.core.display import (
    badge,
    choice,
    day,
    moment,
    money,
    show_badge,
    show_day,
    table,
)
from apps.core.utils import rupees
from apps.training.display import class_students_table
from apps.training.models import (
    Batch,
    ClassSession,
    Course,
    CourseCategory,
    DemoBooking,
    Enrollment,
    TrainingService,
)

from ..display import add_link, page_url
from ..forms import CourseForm, CourseModuleFormSet
from .base import ContentSection, Section


class CategorySection(ContentSection):
    model = CourseCategory
    queryset = CourseCategory.objects.annotate(course_count=Count("courses"))
    section = "category"
    title = "Course categories"
    one = "category"
    about = "Groups of courses, like Programming or Cloud. Every course needs one."
    columns = [
        ("Name", "name"),
        ("Courses", "course_count"),
        ("Order", "display_order"),
    ]
    search_fields = ["name"]
    fields = ["name", "description", "icon", "display_order", "is_active"]


class CourseFormMixin:
    """Saves the course and its syllabus modules together."""

    template_name = "backend/course_form.html"

    def get_context_data(self, **kwargs):
        kwargs.setdefault("modules", CourseModuleFormSet(instance=self.object))
        return super().get_context_data(**kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object() if "pk" in self.kwargs else None
        form = self.get_form()
        modules = CourseModuleFormSet(request.POST, instance=self.object)
        if all([form.is_valid(), modules.is_valid()]):
            with transaction.atomic():
                response = self.form_valid(form)
                modules.instance = self.object
                modules.save()
            return response
        return self.render_to_response(
            self.get_context_data(form=form, modules=modules)
        )


class CourseSection(ContentSection):
    model = Course
    queryset = Course.objects.select_related("category").annotate(
        module_count=Count("modules")
    )
    section = "course"
    title = "Courses"
    one = "course"
    about = "Courses you teach. Add the syllabus inside each course."
    columns = [
        ("Name", "name"),
        ("Category", "category"),
        ("Duration", "duration"),
        ("Mode", choice("mode")),
        ("Fee", money("fee")),
        ("Modules", "module_count"),
    ]
    search_fields = ["name", "short_description", "category__name"]
    filters = ["category", "mode"]
    edit_form = CourseForm
    page_mixins = {"add": CourseFormMixin, "edit": CourseFormMixin}
    needs = [
        (
            CourseCategory,
            "category",
            "Add a category first. Then you can add a course.",
        )
    ]


class BatchSection(Section):
    model = Batch
    queryset = Batch.objects.select_related("course", "trainer__user").with_seats()
    section = "batch"
    title = "Batches"
    one = "batch"
    about = "A batch is one group of students who learn a course together."
    columns = [
        ("Batch", "name"),
        ("Course", "course"),
        ("Trainer", "trainer"),
        ("Starts", day("start_date")),
        ("Seats filled", lambda batch: f"{batch.seats_taken} / {batch.capacity}"),
        ("Status", badge()),
    ]
    search_fields = ["name", "course__name"]
    filters = ["status", "mode", "course"]
    fields = [
        "course",
        "name",
        "mode",
        "trainer",
        "start_date",
        "end_date",
        "start_time",
        "end_time",
        "days",
        "location",
        "meeting_link",
        "capacity",
        "fee",
        "status",
    ]
    prefill = ["course"]
    needs = [(Course, "course", "Add a course first. Then you can add a batch.")]
    delete_hint = "You can change its status to Cancelled."

    def get_summary(self, batch):
        return [
            ("Fee for a new student", rupees(batch.current_fee)),
            ("Seats filled", f"{batch.seats_taken} / {batch.capacity}"),
        ]

    def get_related(self, batch):
        enrollments = batch.enrollments.select_related("student__user").with_money()
        return [
            table(
                "Students in this batch",
                ["Student", "Phone", "Balance", "Status"],
                [
                    (
                        page_url("enrollment", "edit", item.pk),
                        [
                            item.student,
                            item.student.user.phone,
                            rupees(item.left_sum),
                            show_badge(item),
                        ],
                    )
                    for item in enrollments
                ],
                add=("Enrol a student", add_link("enrollment", batch=batch.pk)),
            ),
            table(
                "Classes",
                ["Class", "Date", "Came", "Video", "Watched"],
                [
                    (
                        page_url("class", "edit", item.pk),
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
                add=("Add a class", add_link("class", batch=batch.pk)),
            ),
        ]


class ClassSection(Section):
    model = ClassSession
    queryset = ClassSession.objects.select_related("batch__course").with_counts()
    section = "class"
    title = "Classes and videos"
    one = "class"
    about = "Every class that trainers taught. Open one to see who watched the video."
    columns = [
        ("Class", "title"),
        ("Batch", "batch"),
        ("Date", day("class_date")),
        ("Came", "present_count"),
        ("Video", lambda item: "Yes" if item.has_video else "No video yet"),
        ("Watched", "watched_count"),
    ]
    search_fields = [
        "title",
        "topics",
        "batch__name",
        "batch__course__name",
        "batch__trainer__user__first_name",
    ]
    fields = [
        "batch",
        "title",
        "class_date",
        "topics",
        "video_file",
        "video_link",
        "notes_file",
    ]
    prefill = ["batch"]
    needs = [(Batch, "batch", "Add a batch first. Then you can add a class.")]

    def get_related(self, item):
        return [
            class_students_table(
                item, lambda student: page_url("enrollment", "edit", student.pk)
            )
        ]


class DemoSection(Section):
    model = DemoBooking
    queryset = DemoBooking.objects.select_related("course")
    section = "demo"
    title = "Demo bookings"
    one = "demo booking"
    about = "People who want a free demo class. Call them and set a date."
    columns = [
        ("Name", "name"),
        ("Phone", "phone"),
        ("Course", "course"),
        ("Wants", day("preferred_date")),
        ("Demo date", moment("scheduled_at")),
        ("Status", badge()),
    ]
    search_fields = ["name", "email", "phone"]
    filters = ["status", "course"]
    fields = [
        "course",
        "name",
        "email",
        "phone",
        "preferred_mode",
        "preferred_date",
        "message",
        "scheduled_at",
        "status",
        "admin_note",
    ]
    needs = [(Course, "course", "Add a course first. Then you can add a demo.")]


class EnrollmentSection(Section):
    model = Enrollment
    queryset = Enrollment.objects.select_related(
        "student__user", "batch__course"
    ).with_money()
    section = "enrollment"
    title = "Enrolments"
    one = "enrolment"
    about = "Students who joined a batch, and how much they still have to pay."
    columns = [
        ("Student", "student"),
        ("Batch", "batch"),
        ("Total", money("total_fee")),
        ("Paid", money("paid_sum")),
        ("Balance", money("left_sum")),
        ("Status", badge()),
    ]
    search_fields = [
        "student__user__first_name",
        "student__user__last_name",
        "student__user__email",
        "student__user__phone",
        "batch__name",
        "batch__course__name",
    ]
    filters = ["status"]
    fields = [
        "student",
        "batch",
        "fee",
        "discount",
        "status",
        "completed_on",
        "certificate_number",
        "admin_note",
    ]
    prefill = ["student", "batch"]
    needs = [
        (Batch, "batch", "Add a batch first. Then you can enrol a student."),
        (StudentProfile, "student", "Add a student first. Then you can enrol them."),
    ]
    locks = {"batch": Batch}
    delete_hint = "You can change its status to Cancelled."

    def get_summary(self, enrollment):
        return [
            ("Total after discount", rupees(enrollment.total_fee)),
            ("Paid", rupees(enrollment.paid_sum)),
            ("Balance", rupees(enrollment.left_sum)),
        ]

    def get_related(self, enrollment):
        add = ("Record a payment", add_link("payment", enrollment=enrollment.pk))
        return [payments_table(enrollment, add)]


def payments_table(item, add):
    """Payments of an enrolment or a quote request."""
    return table(
        "Payments",
        ["Amount", "Method", "Date", "Receipt", "Status"],
        [
            (
                page_url("payment", "edit", payment.pk),
                [
                    rupees(payment.amount),
                    payment.get_method_display(),
                    show_day(payment.paid_at),
                    payment.receipt_number or "-",
                    show_badge(payment),
                ],
            )
            for payment in item.payments.all()
        ],
        add=add,
    )


class TrainingServiceSection(ContentSection):
    model = TrainingService
    section = "training_service"
    title = "Training services"
    one = "training service"
    about = "Other training work, like Corporate Training or Mock Interviews."
    columns = [
        ("Name", "name"),
        ("Short description", "short_description"),
        ("Order", "display_order"),
    ]
    search_fields = ["name", "short_description"]
    fields = [
        "name",
        "short_description",
        "description",
        "image",
        "icon",
        "display_order",
        "is_active",
    ]
