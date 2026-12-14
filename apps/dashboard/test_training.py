from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.training.models import Course, CourseCategory

User = get_user_model()
PASSWORD = "Strong-pass-123"


def url(name, *args):
    return reverse(f"dashboard:{name}", args=args)


class TrainingPagesTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("b@x.com", PASSWORD))
        self.category = CourseCategory.objects.create(name="Programming")
        self.course = self.make_course("Python")

    def make_course(self, name, **extra):
        data = {"category": self.category, "duration": "6 months", "fee": 40000}
        return Course.objects.create(name=name, **{**data, **extra})

    def course_data(self, modules=(), initial=0, **extra):
        data = {
            "name": "Cloud",
            "category": self.category.pk,
            "duration": "3 months",
            "mode": "both",
            "fee": "25000",
            "display_order": "0",
            "is_active": "on",
            "modules-TOTAL_FORMS": len(modules),
            "modules-INITIAL_FORMS": initial,
            **extra,
        }
        for number, module in enumerate(modules):
            for field, value in module.items():
                data[f"modules-{number}-{field}"] = value
        return data

    def test_only_admin_can_open_every_page(self):
        student = User.objects.create_user("s@x.com", PASSWORD)
        for name in ["category", "course"]:
            pk = getattr(self, name).pk
            pages = [url(f"{name}_list"), url(f"{name}_add")]
            pages += [url(f"{name}_{action}", pk) for action in ["edit", "delete"]]
            for page in pages:
                with self.subTest(page=page):
                    self.client.force_login(User.objects.get(email="b@x.com"))
                    self.assertEqual(self.client.get(page).status_code, 200)
                    self.client.force_login(student)
                    self.assertEqual(self.client.get(page).status_code, 403)
            toggle = url(f"{name}_toggle", pk)
            self.assertEqual(self.client.post(toggle).status_code, 403)
            self.assertEqual(
                self.client.post(url(f"{name}_delete", pk)).status_code, 403
            )
        self.course.refresh_from_db()
        self.assertTrue(self.course.is_active)

    def test_add_course_with_syllabus(self):
        modules = [
            {"title": "Basics", "topics": "EC2", "display_order": 1, "is_active": "on"},
            {"title": "", "topics": "", "display_order": 0, "is_active": "on"},
        ]
        page = self.client.post(url("course_add"), self.course_data(modules))
        self.assertRedirects(page, url("course_list"))
        course = Course.objects.get(slug="cloud")
        self.assertEqual([m.title for m in course.modules.all()], ["Basics"])

    def test_edit_course_and_remove_a_module(self):
        module = self.course.modules.create(title="Old")
        modules = [
            {"id": module.pk, "title": "Old", "display_order": 0, "DELETE": "on"},
            {"title": "New", "display_order": 1, "is_active": "on"},
        ]
        data = self.course_data(modules, initial=1, name="Python Pro")
        self.client.post(url("course_edit", self.course.pk), data)
        self.course.refresh_from_db()
        self.assertEqual((self.course.name, self.course.slug), ("Python Pro", "python"))
        self.assertEqual([m.title for m in self.course.modules.all()], ["New"])

    def test_nothing_is_saved_when_one_part_is_wrong(self):
        bad_module = [{"title": "", "topics": "No name", "display_order": 0}]
        for data in [self.course_data(bad_module), self.course_data(fee="-1")]:
            page = self.client.post(url("course_add"), data)
            self.assertContains(page, "Please correct the fields")
        self.assertEqual(Course.objects.count(), 1)

    def test_search_and_filters(self):
        self.make_course("Java", mode="online", is_active=False)
        cases = {
            "": ["Java", "Python"],
            "q=pyth": ["Python"],
            "mode=online": ["Java"],
            "is_active=False": ["Java"],
            "q=java&is_active=True": [],
            f"category={self.category.pk}": ["Java", "Python"],
            "category=wrong": ["Java", "Python"],
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                page = self.client.get(f"{url('course_list')}?{query}")
                names = sorted(course.name for course in page.context["object_list"])
                self.assertEqual(names, expected)

    def test_pages_keep_the_search(self):
        for number in range(25):
            self.make_course(f"Course {number}")
        page = self.client.get(url("course_list"), {"q": "Course"})
        self.assertContains(page, "q=Course&amp;page=2")
        page = self.client.get(url("course_list"), {"q": "Course", "page": 2})
        self.assertEqual(len(page.context["rows"]), 5)

    def test_show_and_hide(self):
        toggle = url("course_toggle", self.course.pk)
        back = url("course_list") + "?q=Python"
        self.assertRedirects(self.client.post(toggle, {"next": back}), back)
        self.course.refresh_from_db()
        self.assertFalse(self.course.is_active)
        page = self.client.post(toggle, {"next": "https://evil.example/"})
        self.assertRedirects(page, url("course_list"))
        self.assertEqual(self.client.get(toggle).status_code, 405)

    def test_used_category_is_not_deleted(self):
        page = self.client.post(url("category_delete", self.category.pk), follow=True)
        self.assertContains(page, "cannot be deleted")
        self.client.post(url("course_delete", self.course.pk))
        self.client.post(url("category_delete", self.category.pk))
        self.assertFalse(CourseCategory.objects.exists())

    def test_first_course_needs_a_category(self):
        self.course.delete()
        self.category.delete()
        page = self.client.get(url("course_add"), follow=True)
        self.assertContains(page, "Add a category first")

    def test_menu_opens_the_current_group(self):
        menu = self.client.get(url("course_list")).context["menu"]
        opened = [group["title"] for group in menu if group["is_open"]]
        self.assertEqual(opened, ["Training Institute"])
