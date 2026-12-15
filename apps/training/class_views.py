"""Class and video pages for students and trainers."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.generic import CreateView, FormView, UpdateView, View

from apps.accounts.portal import (
    PortalAction,
    PortalFormMixin,
    PortalPage,
    StudentMixin,
    TrainerMixin,
)
from apps.core.display import file_link, show_day

from .display import (
    class_students_table,
    classes_table,
    my_records,
    show_attendance,
    students_of,
)
from .forms import AttendanceForm, TrainerClassForm
from .models import ClassRecord, ClassSession, Enrollment


def class_facts(item):
    return [
        ("Date", show_day(item.class_date)),
        ("Trainer", item.batch.trainer or "-"),
        ("Notes", file_link(item.notes_file, "Download notes")),
        ("What was taught", item.topics),
    ]


# ---------- Student ----------


class StudentClassMixin(StudentMixin):
    menu = "training:student_classes"

    def get_classes(self):
        """All classes of the batches where our team confirmed the student."""
        batches = self.student.enrollments.filter(
            status__in=Enrollment.CAN_SEE_CLASSES
        ).values("batch")
        return ClassSession.objects.filter(batch__in=batches).select_related(
            "batch__course", "batch__trainer__user"
        )

    @cached_property
    def item(self):
        return get_object_or_404(self.get_classes(), pk=self.kwargs["pk"])

    def lock_record(self):
        """Two messages from one video must wait for each other."""
        enrollment = self.student.enrollments.get(
            batch=self.item.batch, status__in=Enrollment.CAN_SEE_CLASSES
        )
        ClassRecord.objects.get_or_create(
            class_session=self.item, enrollment=enrollment
        )
        return ClassRecord.objects.select_for_update().get(
            class_session=self.item, enrollment=enrollment
        )


class StudentClassesView(StudentClassMixin, PortalPage):
    def get_page(self):
        classes = list(self.get_classes())
        records = my_records(self.student)
        missed = to_watch = 0
        for item in classes:
            record = records.get(item.pk)
            if record and record.attendance == ClassRecord.Attendance.ABSENT:
                missed += 1
                to_watch += item.has_video and not record.watched_at
        page = {
            "title": "My classes",
            "about": "Everything your trainer taught. Watch the video of any class.",
            "summary": [
                ("All classes", len(classes)),
                ("Classes you missed", missed),
                ("Missed classes to watch", to_watch),
            ],
            "related": [classes_table(classes, records, show_batch=True)],
        }
        return page


class StudentClassView(StudentClassMixin, PortalPage):
    template_name = "backend/class_page.html"

    def get_mark(self):
        """This text moves over the video. It shows who leaked a copy."""
        user = self.request.user
        return " ".join(filter(None, [str(self.student), user.phone or user.email]))

    def get_page(self):
        item = self.item
        record = my_records(self.student).get(item.pk)
        return {
            "title": item.title,
            "about": str(item.batch),
            "back": ("Back to my classes", reverse("training:student_classes")),
            "class_session": item,
            "record": record,
            "parts": ClassRecord.PARTS,
            "seen_parts": record.watched_parts if record else [],
            "can_track": True,
            "mark": self.get_mark(),
            "needs_promise": item.has_video and not self.student.video_promise_at,
            "is_locked": self.student.videos_locked,
            "max_strikes": self.student.MAX_STRIKES,
            "summary": [("Attendance", show_attendance(record)), *class_facts(item)],
        }


class StudentProgressView(StudentClassMixin, View):
    """The video player calls this when the student plays a new part."""

    http_method_names = ["post"]

    def post(self, request, pk):
        if not self.item.has_video:
            raise Http404
        parts = request.POST.getlist("part")
        allowed = {str(number) for number in range(ClassRecord.PARTS)}
        # Parts are only for our own player, not for YouTube or Drive links.
        if not set(parts) <= allowed or (parts and not self.item.video_file):
            return HttpResponseBadRequest("Wrong part")
        with transaction.atomic():
            record = self.lock_record()
            record.add_parts(int(part) for part in parts)
        return JsonResponse(
            {"percent": record.percent, "watched": bool(record.watched_at)}
        )


class StudentPromiseView(StudentClassMixin, PortalAction):
    """The student promises one time, before the first class video."""

    @property
    def next_url(self):
        return reverse("training:student_class", args=[self.kwargs["pk"]])

    def run(self):
        if not self.item.has_video:
            raise Http404
        if self.request.POST.get("promise") != "yes":
            raise ValidationError("Please tick the box first.")
        if not self.student.video_promise_at:
            self.student.video_promise_at = timezone.now()
            self.student.save(update_fields=["video_promise_at", "updated_at"])
        return "Thank you. You can watch your class videos now."


class StudentStrikeView(StudentClassMixin, View):
    """The video player calls this when the student presses a recording key."""

    http_method_names = ["post"]

    def post(self, request, pk):
        if not self.item.video_file:
            raise Http404
        with transaction.atomic():
            student = self.student.add_strike()
        left = student.MAX_STRIKES - student.video_strikes
        return JsonResponse({"locked": student.videos_locked, "left": max(left, 0)})


class StudentWatchedView(StudentClassMixin, PortalAction):
    """The "I watched this video" button. Only for links."""

    @property
    def next_url(self):
        return reverse("training:student_class", args=[self.kwargs["pk"]])

    def run(self):
        if not self.item.video_link:
            raise ValidationError("Please watch the video on this page.")
        record = self.lock_record()
        now = timezone.now()
        record.started_at = record.started_at or now
        record.watched_at = record.watched_at or now
        record.save()
        return "Saved. Your trainer can see that you watched it."


# ---------- Trainer ----------


class TrainerClassMixin(TrainerMixin):
    menu = "training:trainer_batches"

    def get_queryset(self):
        return ClassSession.objects.filter(batch__trainer=self.trainer).select_related(
            "batch__course", "batch__trainer__user"
        )

    @cached_property
    def item(self):
        return get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])

    def class_url(self, pk):
        return reverse("training:trainer_class", args=[pk])


class TrainerClassView(TrainerClassMixin, PortalPage):
    template_name = "backend/class_page.html"

    def get_page(self):
        item = self.item
        edit = reverse("training:trainer_class_edit", args=[item.pk])
        students = class_students_table(item)
        students["add"] = (
            "Mark attendance",
            reverse("training:trainer_attendance", args=[item.pk]),
        )
        page = {
            "title": item.title,
            "about": str(item.batch),
            "back": (
                "Back to the batch",
                reverse("training:trainer_batch", args=[item.batch_id]),
            ),
            "button": ("Edit class or video", edit),
            "class_session": item,
            "summary": class_facts(item),
            "related": [students],
        }
        if not item.has_video:
            page["notice"] = (
                "Add the video, so students who missed the class can watch it.",
                "Add video",
                edit,
            )
        return page


class TrainerClassFormMixin(TrainerClassMixin, PortalFormMixin):
    form_class = TrainerClassForm
    button = "Save class"
    done = "The class is saved."

    def get_success_url(self):
        return self.class_url(self.object.pk)


class TrainerClassAddView(TrainerClassFormMixin, CreateView):
    title = "Add a class"

    @cached_property
    def batch(self):
        return get_object_or_404(
            self.trainer.batches.select_related("course"), pk=self.kwargs["batch_pk"]
        )

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = ClassSession(batch=self.batch)
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        url = reverse("training:trainer_batch", args=[self.batch.pk])
        context.update(about=str(self.batch), back=("Back to the batch", url))
        return context


class TrainerClassEditView(TrainerClassFormMixin, UpdateView):
    title = "Edit class"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["back"] = ("Back to the class", self.class_url(self.object.pk))
        return context


class TrainerAttendanceView(TrainerClassMixin, FormView):
    template_name = "backend/portal_form.html"
    form_class = AttendanceForm

    def get_form_kwargs(self):
        return {
            **super().get_form_kwargs(),
            "class_session": self.item,
            "enrollments": students_of(self.item.batch),
        }

    def form_valid(self, form):
        with transaction.atomic():
            form.save()
        messages.success(self.request, "Attendance is saved.")
        return redirect(self.class_url(self.item.pk))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title="Mark attendance",
            about=f"{self.item}, {show_day(self.item.class_date)}. "
            "Tick the students who came.",
            button="Save attendance",
            back=("Back to the class", self.class_url(self.item.pk)),
        )
        return context
