"""Open jobs for the public Jobs page."""
from .models import JobOpening


def lakh(amount):
    """350000 -> 3.5. People in India read yearly salaries in lakh."""
    return f"{amount / 100000:.2f}".rstrip("0").rstrip(".")


def salary_text(job):
    if job.min_salary and job.max_salary:
        if job.min_salary == job.max_salary:
            return f"₹{lakh(job.min_salary)} lakh a year"
        return f"₹{lakh(job.min_salary)} to {lakh(job.max_salary)} lakh a year"
    if job.min_salary:
        return f"From ₹{lakh(job.min_salary)} lakh a year"
    if job.max_salary:
        return f"Up to ₹{lakh(job.max_salary)} lakh a year"
    return ""


def experience_text(job):
    if job.max_experience is None:
        return f"{job.min_experience}+ years" if job.min_experience else "Freshers can apply"
    if job.max_experience == job.min_experience:
        return f"{job.min_experience} years" if job.min_experience else "Freshers"
    return f"{job.min_experience} to {job.max_experience} years"


def website_jobs(user):
    """
    Everything the Jobs page needs. The company name is not here, because visitors
    should apply through us. Students see it after they log in.
    """
    jobs = list(JobOpening.objects.open().select_related("industry"))
    for job in jobs:
        job.salary_text = salary_text(job)
        job.experience_text = experience_text(job)
    is_student = user.is_authenticated and user.is_student
    applied = set()
    if is_student:
        applied = set(
            JobOpening.objects.filter(applications__student__user=user).values_list(
                "pk", flat=True
            )
        )
    kinds = {job.get_job_type_display() for job in jobs}
    modes = {job.get_work_mode_display() for job in jobs}
    return {
        "jobs": jobs,
        # A filter with only one answer does not help anybody.
        "filters": [sorted(group) for group in (kinds, modes) if len(group) > 1],
        "applied": applied,
        "is_student": is_student,
        "can_apply": is_student or not user.is_authenticated,
    }
