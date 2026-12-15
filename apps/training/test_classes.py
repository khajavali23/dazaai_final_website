"""Tests for classes, attendance, videos and watch tracking."""
from datetime import timedelta
from unittest import mock

from django.core.files.storage import InMemoryStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.accounts.test_portal import PortalCase

from .models import Batch, ClassRecord, ClassSession, Enrollment

VIDEO = bytes(range(256)) * 10  # 2560 bytes


class ClassCase(PortalCase):
    def setUp(self):
        self.storage = InMemoryStorage(base_url="/files/")
        for name in ("video_file", "notes_file"):
            patch = mock.patch.object(
                ClassSession._meta.get_field(name), "storage", self.storage
            )
            patch.start()
            self.addCleanup(patch.stop)
        Batch.objects.update(capacity=5)
        self.student.video_promise_at = timezone.now()
        self.student.save()
        self.item = Enrollment.objects.create(
            student=self.student, batch=self.batch, status="active"
        )
        self.lesson = ClassSession.objects.create(
            batch=self.batch, title="Loops", topics="For loop",
            video_file=SimpleUploadedFile("a.mp4", VIDEO),
        )

    def form_data(self, **values):
        return {
            "title": "Functions", "class_date": timezone.localdate().isoformat(),
            "topics": "def", **values,
        }

    def progress(self, *parts):
        return self.client.post(
            reverse("training:student_progress", args=[self.lesson.pk]),
            {"part": [str(part) for part in parts]},
        )


class TrainerClassTests(ClassCase):
    def setUp(self):
        super().setUp()
        self.login(self.trainer)

    def test_add_a_class_with_video_then_see_who_watched(self):
        data = self.form_data(video_file=SimpleUploadedFile("My Class.MP4", VIDEO))
        page = self.send("training:trainer_class_add", self.batch.pk, data=data)
        lesson = ClassSession.objects.get(title="Functions")
        self.assertEqual(lesson.batch, self.batch)
        self.assertRegex(lesson.video_file.name, r"^class_videos/[0-9a-f]{32}\.mp4$")
        self.assertContains(page, "student1")
        self.assertContains(page, "Not watched")
        self.assertContains(self.open("training:trainer_batch", self.batch.pk), "Functions")

    def test_wrong_class_details(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        video = SimpleUploadedFile("a.mp4", VIDEO)
        for values, text in [
            ({"class_date": tomorrow}, "after you teach it"),
            ({"video_file": SimpleUploadedFile("a.html", b"<script>")}, "not allowed"),
            ({"video_file": video, "video_link": "https://x.com/v"}, "not both"),
            ({"video_link": "javascript:alert(1)"}, "valid URL"),
            ({"topics": ""}, "required"),
        ]:
            with self.subTest(text=text):
                page = self.send(
                    "training:trainer_class_add", self.batch.pk,
                    data=self.form_data(**values),
                )
                self.assertContains(page, text)
        self.assertEqual(ClassSession.objects.count(), 1)

    def test_attendance(self):
        other = Enrollment.objects.create(
            student=self.other_student, batch=self.batch, status="active"
        )
        page = ("training:trainer_attendance", self.lesson.pk)
        self.assertEqual(self.open(*page).content.count(b" checked"), 2)
        self.send(*page, data={f"student_{self.item.pk}": "on"})
        marks = dict(ClassRecord.objects.values_list("enrollment", "attendance"))
        self.assertEqual(marks, {self.item.pk: "present", other.pk: "absent"})
        self.assertEqual(self.open(*page).content.count(b" checked"), 1)

    def test_attendance_does_not_remove_watch_progress(self):
        self.login(self.student)
        self.progress(*range(18))
        self.login(self.trainer)
        self.send("training:trainer_attendance", self.lesson.pk)
        record = ClassRecord.objects.get()
        self.assertEqual((record.attendance, record.percent), ("absent", 90))
        self.assertIsNotNone(record.watched_at)

    def test_new_video_removes_old_file_and_old_progress(self):
        self.login(self.student)
        self.progress(*range(20))
        self.login(self.trainer)
        old = self.lesson.video_file.name
        with self.captureOnCommitCallbacks(execute=True):
            self.send(
                "training:trainer_class_edit", self.lesson.pk,
                data=self.form_data(title="Only the title"),
            )
        self.assertTrue(self.storage.exists(old))
        self.assertEqual(ClassRecord.objects.get().percent, 100)
        with self.captureOnCommitCallbacks(execute=True):
            self.send(
                "training:trainer_class_edit", self.lesson.pk,
                data=self.form_data(video_file=SimpleUploadedFile("b.mp4", b"new")),
            )
        self.assertFalse(self.storage.exists(old))
        record = ClassRecord.objects.get()
        self.assertEqual((record.percent, record.watched_at), (0, None))

    def test_deleted_class_removes_its_files(self):
        name = self.lesson.video_file.name
        with self.captureOnCommitCallbacks(execute=True):
            ClassSession.objects.all().delete()
        self.assertFalse(self.storage.exists(name))

    def test_other_trainer_cannot_do_anything(self):
        self.login(self.other_trainer)
        pages = [
            ("training:trainer_class_add", self.batch.pk),
            ("training:trainer_class", self.lesson.pk),
            ("training:trainer_class_edit", self.lesson.pk),
            ("training:trainer_attendance", self.lesson.pk),
        ]
        for name, pk in pages:
            with self.subTest(page=name):
                self.assertEqual(self.open(name, pk).status_code, 404)
                page = self.client.post(reverse(name, args=[pk]), self.form_data())
                self.assertIn(page.status_code, (404, 405))


class StudentClassTests(ClassCase):
    def setUp(self):
        super().setUp()
        self.login(self.student)

    def test_student_sees_every_class_and_missed_ones(self):
        ClassRecord.objects.create(
            class_session=self.lesson, enrollment=self.item, attendance="absent"
        )
        page = self.open("training:student_classes")
        for text in ("Loops", "Missed", "Not watched"):
            self.assertContains(page, text)
        self.assertEqual([value for _, value in page.context["summary"]], [1, 1, 1])
        self.progress(*range(18))
        page = self.open("training:student_classes")
        self.assertEqual([value for _, value in page.context["summary"]], [1, 1, 0])

    def test_watch_in_two_visits(self):
        self.assertEqual(self.progress().json(), {"percent": 0, "watched": False})
        self.assertIsNotNone(ClassRecord.objects.get().started_at)
        self.assertEqual(
            self.progress(*range(9)).json(), {"percent": 45, "watched": False}
        )
        self.progress(*range(5, 9))
        self.assertEqual(
            self.progress(*range(9, 18)).json(), {"percent": 90, "watched": True}
        )
        self.login(self.trainer)
        self.assertContains(self.open("training:trainer_class", self.lesson.pk), "90%")

    def test_wrong_parts_are_rejected(self):
        for part in ("20", "-1", "x", "1.5", "²"):
            self.assertEqual(self.progress(part).status_code, 400)
        self.assertFalse(ClassRecord.objects.exists())

    def test_button_works_only_for_links(self):
        page = ("training:student_watched", self.lesson.pk)
        self.send(*page)
        self.assertFalse(ClassRecord.objects.exclude(watched_at=None).exists())
        ClassSession.objects.update(video_file="", video_link="https://x.com/v")
        self.assertEqual(self.progress(1).status_code, 400)
        self.send(*page)
        self.login(self.trainer)
        shown = self.open("training:trainer_class", self.lesson.pk)
        self.assertContains(shown, "Student said yes")

    def test_only_confirmed_students_of_the_batch(self):
        pages = [
            ("training:student_class", 404), ("training:student_progress", 404),
            ("training:student_watched", 404),
        ]
        for status in ("pending", "cancelled"):
            Enrollment.objects.update(status=status)
            for name, code in pages:
                url = reverse(name, args=[self.lesson.pk])
                call = self.client.get if name.endswith("_class") else self.client.post
                with self.subTest(status=status, page=name):
                    self.assertEqual(call(url).status_code, code)
            self.assertNotContains(self.open("training:student_classes"), "Loops")


class VideoFileTests(ClassCase):
    def get(self, value=None):
        headers = {"Range": value} if value else {}
        return self.client.get(self.lesson.video_file.url, headers=headers)

    def test_who_can_open_the_video(self):
        for person, code in [
            (self.student, 200), (self.trainer, 200), (self.boss, 200),
            (self.other_student, 404), (self.other_trainer, 404), (self.company, 404),
        ]:
            with self.subTest(person=str(person)):
                self.login(person)
                self.assertEqual(self.get().status_code, code)
        self.client.logout()
        self.assertEqual(self.get().status_code, 302)
        Enrollment.objects.update(status="pending")
        self.login(self.student)
        self.assertEqual(self.get().status_code, 404)

    def test_jump_inside_the_video(self):
        self.login(self.student)
        full = self.get()
        self.assertEqual(full["Content-Type"], "video/mp4")
        self.assertEqual(full.getvalue(), VIDEO)
        for value, piece, shown in [
            ("bytes=0-1", VIDEO[:2], "bytes 0-1/2560"),
            ("bytes=100-", VIDEO[100:], "bytes 100-2559/2560"),
            ("bytes=2500-9999", VIDEO[2500:], "bytes 2500-2559/2560"),
            ("bytes=-10", VIDEO[-10:], "bytes 2550-2559/2560"),
        ]:
            with self.subTest(range=value):
                page = self.get(value)
                self.assertEqual(page.status_code, 206)
                self.assertEqual(page.getvalue(), piece)
                self.assertEqual(page["Content-Range"], shown)
                self.assertEqual(int(page["Content-Length"]), len(piece))
        self.assertEqual(self.get("bytes=2560-").status_code, 416)
        self.assertEqual(self.get("bytes=9-3").status_code, 416)

    def test_student_cannot_save_the_video_from_its_link(self):
        url = self.lesson.video_file.url
        for person, place, code in [
            (self.student, "video", 200), (self.student, "document", 404),
            (self.student, "empty", 404), (self.trainer, "document", 200),
        ]:
            with self.subTest(person=str(person), place=place):
                self.login(person)
                page = self.client.get(url, headers={"Sec-Fetch-Dest": place})
                self.assertEqual(page.status_code, code)
        self.assertIn("no-store", page["Cache-Control"])

    def test_student_name_is_on_the_video(self):
        url = reverse("training:student_class", args=[self.lesson.pk])
        user = self.student.user
        user.first_name, user.phone = "Sita", "9876543210"
        user.save()
        self.login(self.student)
        page = self.client.get(url)
        self.assertContains(page, "9876543210\"")
        self.assertContains(page, "backend/js/protect.js")
        self.assertNotContains(page, "<video controls")


class StrikeTests(ClassCase):
    def strike(self):
        # Two presses inside 3 seconds are one press, so move the old one back.
        type(self.student).objects.filter(pk=self.student.pk).update(
            last_strike_at=timezone.now() - timedelta(minutes=1)
        )
        url = reverse("training:student_strike", args=[self.lesson.pk])
        return self.client.post(url)

    def test_three_tries_lock_the_videos_until_admin_opens_them(self):
        page = reverse("training:student_class", args=[self.lesson.pk])
        video = self.lesson.video_file.url
        self.login(self.student)
        self.assertEqual(self.strike().json(), {"locked": False, "left": 2})
        self.assertEqual(self.strike().json(), {"locked": False, "left": 1})
        self.assertEqual(self.client.get(video).status_code, 200)
        self.assertEqual(self.strike().json(), {"locked": True, "left": 0})
        self.assertEqual(self.client.get(video).status_code, 404)
        self.assertContains(self.client.get(page), "videos are locked")
        self.assertNotContains(self.client.get(page), "class-video\" playsinline")

        self.login(self.trainer)
        lesson = reverse("training:trainer_class", args=[self.lesson.pk])
        self.assertContains(self.client.get(lesson), "3, videos locked")

        self.login(self.boss)
        self.assertContains(self.client.get("/dashboard/"), "Students with locked videos")
        students = reverse("dashboard:student_list") + "?videos_locked=True"
        self.assertContains(self.client.get(students), "Open videos")
        self.client.post(
            reverse("dashboard:student_action", args=[self.student.pk, "open_videos"])
        )
        self.login(self.student)
        self.assertEqual(self.client.get(video).status_code, 200)
        self.assertEqual(self.strike().json(), {"locked": False, "left": 2})

    def test_one_press_is_one_try_and_strangers_cannot_send_it(self):
        url = reverse("training:student_strike", args=[self.lesson.pk])
        self.login(self.student)
        self.client.post(url)
        self.assertEqual(self.client.post(url).json()["left"], 2)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.login(self.other_student)
        self.assertEqual(self.client.post(url).status_code, 404)


class PromiseTests(ClassCase):
    def test_student_promises_before_the_first_video(self):
        type(self.student).objects.update(video_promise_at=None)
        page = reverse("training:student_class", args=[self.lesson.pk])
        promise = reverse("training:student_promise", args=[self.lesson.pk])
        video = self.lesson.video_file.url
        self.login(self.student)
        self.assertContains(self.client.get(page), "I will not record or share")
        self.assertNotContains(self.client.get(page), video)
        self.assertEqual(self.client.get(video).status_code, 404)
        self.assertContains(self.client.post(promise, follow=True), "tick the box")
        self.assertEqual(self.client.get(video).status_code, 404)
        self.client.post(promise, {"promise": "yes"})
        self.assertContains(self.client.get(page), video)
        self.assertEqual(self.client.get(video).status_code, 200)
        self.login(self.boss)
        edit = reverse("dashboard:student_edit", args=[self.student.pk])
        self.assertContains(self.client.get(edit), "Promised not to share videos")
        self.assertNotContains(self.client.get(edit), "Not yet")


class OneDeviceTests(ClassCase):
    def test_new_login_closes_the_old_one_only_for_students(self):
        for person, code in [(self.student, 302), (self.trainer, 200)]:
            with self.subTest(person=str(person)):
                first, second = self.client_class(), self.client_class()
                first.force_login(person.user)
                self.assertEqual(first.get("/password/change/").status_code, 200)
                second.force_login(person.user)
                self.assertEqual(second.get("/password/change/").status_code, 200)
                self.assertEqual(first.get("/password/change/").status_code, code)
        first.logout()

    def test_old_device_sees_why(self):
        old = self.client_class()
        old.force_login(self.student.user)
        self.login(self.student)
        self.assertContains(old.get("/student/", follow=True), "another device")
        self.assertEqual(self.client.get("/student/").status_code, 200)

    def test_new_password_keeps_this_device(self):
        user = self.student.user
        user.set_password("Plum-Gold-2026")
        user.save()
        self.login(self.student)
        self.client.post("/password/change/", {
            "old_password": "Plum-Gold-2026",
            "new_password1": "New-Gold-2027", "new_password2": "New-Gold-2027",
        })
        self.assertEqual(self.client.get("/student/").status_code, 200)


class TrainerHomeTests(ClassCase):
    def numbers(self):
        page = self.client.get(reverse("training:trainer_home"))
        self.assertEqual(page.status_code, 200)
        return [value for label, value in page.context["summary"]], page

    def test_work_list_follows_the_database(self):
        self.login(self.trainer)
        # batches, students, no video, no attendance, need help
        self.assertEqual(self.numbers()[0], [1, 1, 0, 1, 0])
        second = ClassSession.objects.create(
            batch=self.batch, title="No video class", topics="x"
        )
        numbers, page = self.numbers()
        self.assertEqual(numbers, [1, 1, 1, 2, 0])
        self.assertContains(page, "No video class")
        for lesson in (self.lesson, second):
            ClassRecord.objects.create(
                class_session=lesson, enrollment=self.item, attendance="absent"
            )
        numbers, page = self.numbers()
        self.assertEqual(numbers, [1, 1, 1, 0, 1])
        help_row = page.context["related"][2]["rows"][0][1]
        self.assertEqual((help_row[0], help_row[3]), (self.student, 2))
        ClassRecord.objects.update(watched_at=timezone.now())
        self.assertEqual(self.numbers()[0], [1, 1, 1, 0, 0])
        Batch.objects.update(status="completed")
        self.assertEqual(self.numbers()[0], [0, 0, 0, 0, 0])

    def test_other_trainer_sees_nothing(self):
        self.login(self.other_trainer)
        numbers, page = self.numbers()
        self.assertEqual(numbers, [0, 0, 0, 0, 0])
        self.assertNotContains(page, "Loops")
