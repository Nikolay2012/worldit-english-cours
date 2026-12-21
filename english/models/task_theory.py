from django.db import models


class TaskTheory(models.Model):
    
    task = models.ForeignKey(
        "english.EnglishTask",
        on_delete=models.CASCADE,
        related_name="task_links"
    )
    theory = models.ForeignKey(
        "english.Theory",
        on_delete=models.CASCADE,
        related_name="theory_links"
    )
    order = models.IntegerField()
    
    class Meta:
        
        constraints = [
            models.UniqueConstraint(
                fields=["task", "theory"],
                name="unique_theory_block_in_task"
            ),
            models.UniqueConstraint(
                fields=["task", "order"],
                name="unique_theory_block_order_in_task"
            )
        ]
