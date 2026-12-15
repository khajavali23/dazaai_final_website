"""Class tables for students, trainers and admin."""
from django.urls import reverse
from django.utils.html import format_html

from apps.core.display import show_badge, show_day, show_time, table

from .models import ClassRecord, Enrollment


def label(style, text):
    return format_html('<span class="status {}">{}</span>', style, text)


def show_attendance(record):
    if record and record.attendance:
        return show_badge(record, "attendance")
    return "Not marked"


def show_video(class_session, record):
    """Did this student watch the video?"""
    if not class_session.has_video:
        return "No video yet"
    if record and record.watched_at:
        return label("watched", "Watched")
    if record and record.started_at:
        text = f"Watched {record.percent}%" if class_session.video_file else "Opened"
        return label("started", text)
    return label("not_watched", "Not watched")


def show_strikes(student):
    """How many times the student pressed a recording key."""
    if student.videos_locked:
        return label("absent", f"{student.video_strikes}, videos locked")
    return student.video_strikes


def classes_table(classes, records, show_batch=False):
    """For a student. records: {class id: ClassRecord}."""
    headings = ["Class", "Date", "Attendance", "Video"]
    rows = []
    for item in classes:
        record = records.get(item.pk)
        cells = [
            item.title,
            show_day(item.class_date),
            show_attendance(record),
            show_video(item, record),
        ]
        if show_batch:
            cells.insert(1, item.batch)
        rows.append((reverse("training:student_class", args=[item.pk]), cells))
    if show_batch:
        headings.insert(1, "Batch")
    return table(
        "Classes", headings, rows, empty="Your trainer has not added a class yet."
    )


def class_students_table(class_session, get_url=None):
    """For the trainer and admin: who came, and who watched the video."""
    records = {
        record.enrollment_id: record for record in class_session.records.all()
    }
    rows = []
    for item in students_of(class_session.batch):
        record = records.get(item.pk)
        how = "-"
        if record and record.watched_at:
            # With a link we cannot check, so the student tells us.
            how = f"{record.percent}%" if record.watched_parts else "Student said yes"
        elif record and record.started_at and class_session.video_file:
            how = f"{record.percent}%"
        seen_on = record and (record.watched_at or record.started_at)
        rows.append(
            (
                get_url(item) if get_url else "",
                [
                    item.student,
                    show_attendance(record),
                    show_video(class_session, record),
                    how,
                    show_time(seen_on),
                    show_strikes(item.student),
                ],
            )
        )
    return table(
        "Who came and who watched",
        ["Student", "Attendance", "Video", "How much", "Date", "Recording tries"],
        rows,
        empty="No active students in this batch yet.",
    )


def students_of(batch):
    """Students who can see the classes of this batch."""
    return (
        batch.enrollments.filter(status__in=Enrollment.CAN_SEE_CLASSES)
        .select_related("student__user")
        .order_by("student__user__first_name", "pk")
    )


def my_records(student):
    """All class records of one student, as {class id: ClassRecord}."""
    records = ClassRecord.objects.filter(
        enrollment__student=student,
        enrollment__status__in=Enrollment.CAN_SEE_CLASSES,
    )
    return {record.class_session_id: record for record in records}
