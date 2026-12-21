from django.db import models


class Theory(models.Model):

    task = models.ManyToManyField(
        "english.EnglishTask",
        related_name="theories",
        through="english.TaskTheory"
    )
    
    title = models.CharField(max_length=255)
    text = models.TextField()
    
    def __str__(self):
        return f"<Theory: {self.title}>"
