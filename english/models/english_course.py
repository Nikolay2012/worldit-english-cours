from django.db import models


class EnglishCourse(models.Model):
    
    level_choices =  (
        ("A1", "A1"),
        ("A2", "A2"),
        ("B1", "B1"),
        ("B2", "B2"),
        ("C1", "C1"),
        ("C2", "C2"),
    )
    
    course = models.OneToOneField(
        "courses.Course",
        related_name="english",
        on_delete=models.CASCADE
    )
    
    level = models.CharField(
        max_length=2,
        choices=level_choices
    )
    
    def __str__(self):
        return f"English course: {self.course.name} {self.level}"
