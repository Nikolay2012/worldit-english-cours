"""
Чтение теории задания: блоки для показа и данные для редактора
Сохранением занимается TheoryEditService (services/theory_edit.py)

Блок теории (Theory) может быть прикреплён к нескольким заданиям,
порядок блока в каждом задании свой и хранится в связи TaskTheory

Публичные методы:
-.get_blocks() - блоки теории задания по порядку, для панели «Допомога»
-.get_existing_blocks() - блоки, которые можно прикрепить к заданию
(режим «Обрати існуючу»): из того же курса, ещё не прикреплённые к этому заданию,
последние созданные, не больше EXISTING_BLOCKS_LIMIT
-.get_course_theories() - все блоки теории курса, к которому относится задание
По ним же TheoryEditService проверяет, можно ли прикрепить блок
-.get_lesson_tasks() - активные задания того же урока, у которых бывает теория
(THEORY_TASK_TYPES): сначала основной урок, затем домашняя практика

Если у задания нет урока:
-get_course_theories и get_existing_blocks вернут пустой результат
-get_lesson_tasks вернёт только само задание

Формат блока для показа (items) - метод ._get_theory_blocks():
-{"type": "title", "text"} - заголовок
-{"type": "text", "parts": [{"text", "accent"}]} - абзац,
разбитый на обычные и выделенные фрагменты
-{"type": "image", "src", "alt"} - картинка
Пустые части пропускаются

Формат существующего блока - метод ._get_existing_block():
-id, title, text, images, task_ids - данные для карточки в редакторе
-items - тот же формат показа, для предпросмотра
(поэтому предпросмотр совпадает с тем, что увидит студент)

Разметка текста теории:
-пустая строка - новый абзац (одиночный перенос абзац не создаёт)
-{текст} - выделенный фрагмент
"""

import re

from django.db.models import F, Case, Prefetch, QuerySet, When

from english.models.english_task import EnglishTask
from english.models.theory import Theory
from english.models.theory_image import TheoryImage


class TheoryService:
    
    ACCENT_PATTERN = re.compile(r"\{([^{}]+)\}")
    PARAGRAPH_PATTERN = re.compile(r"\n\s*\n")
    THEORY_TASK_TYPES = ["sentences"]
    # Пока что показываем 50 блоков теории в принципе
    # В будущем, возможно, будет добавлена пагинация с поиском
    EXISTING_BLOCKS_LIMIT = 50
    
    def __init__(self, task: EnglishTask):
        self.task = task
    
    def _get_theory_blocks(self, theory: Theory) -> list[dict]:
        
        blocks = []
        title = (theory.title or "").strip()
        
        if title:
            blocks.append({
                "type": "title",
                "text": title
            })
        
        for paragraph in self._split_paragraphs(text=theory.text or ""):
            blocks.append({
                "type": "text",
                "parts": self._get_parts(paragraph=paragraph)
            })
        
        for image in theory.images.all():
            blocks.append({
                "type": "image",
                "src": image.image.url,
                "alt": title
            })
        
        return blocks
    
    def get_blocks(self) -> list[dict]:
        
        blocks = []
        
        theories = Theory.objects.filter(
            theory_links__task=self.task
        ).annotate(
            task_order=F("theory_links__order")
        ).prefetch_related(
            Prefetch("images", queryset=TheoryImage.objects.order_by('order'))
        ).order_by("task_order")
        
        for theory in theories:
            items = self._get_theory_blocks(theory=theory)
            
            if items:
                blocks.append({"items": items})
        
        return blocks
    
    def get_course_theories(self) -> QuerySet:
        
        if self.task.lesson_id is None:
            return Theory.objects.none()
        
        return Theory.objects.filter(
            theory_links__task__lesson__module__course_id=self.task.lesson.module.course_id
        ).distinct()
    
    def get_existing_blocks(self) -> list[dict]:
        
        theories = self.get_course_theories().exclude(
            theory_links__task=self.task
        ).prefetch_related(
            Prefetch("images", queryset=TheoryImage.objects.order_by("order")),
            "theory_links"
        ).order_by("-pk")[:self.EXISTING_BLOCKS_LIMIT]
        
        return [
            self._get_existing_block(theory=theory) for theory in theories
        ]
    
    def _get_existing_block(self, theory: Theory) -> dict: 
        
        return {
            "id": theory.pk,
            "title": theory.title,
            "text": theory.text,
            "images": [
                {
                    "id": image.pk,
                    "name": image.file_name,
                    "url": image.image.url
                } for image in theory.images.all()
            ],
            "task_ids": [link.task_id for link in theory.theory_links.all()],
            "items": self._get_theory_blocks(theory=theory)
        }
    
    # будет использован в форме theory edit для отбора заданий текущего урока
    # и во вьюшке (при формировании её контекста)
    def get_lesson_tasks(self) -> QuerySet:
        
        if self.task.lesson_id is None:
            return EnglishTask.objects.filter(
                pk=self.task.pk
            )
        
        return EnglishTask.objects.filter(
            lesson_id=self.task.lesson_id,
            is_active=True,
            # проверяыем, можно ли выдать теоири по этому типу задания
            # к словам например теория не выдаётся
            type__code__in=self.THEORY_TASK_TYPES
        ).order_by(
            Case(When(block='lesson', then=0), default=1),
            "order"
        )
    
    def _split_paragraphs(self, text: str) -> list[str]:
        
        # Сводим переносы строки к одному формату - \n
        # как на linux/macos
        normalized = text.replace("\r\n", "\n").strip()
        
        return [
            " ".join(paragraph.split())
            for paragraph in self.PARAGRAPH_PATTERN.split(normalized)
            if paragraph.strip()
        ]
    
    def _get_parts(self, paragraph: str) -> list[dict]:
        
        parts = []
        position = 0
        
        # Перебираем отдельно взятый параграф на соответствие ACCENT_PATTER - паттерну выделения
        # Выделение происходит при помощи {}
        # В целом, в цикле записываются выделенные и НЕвыделенные фрагменты текста, 
        # в едином формате
        for match in self.ACCENT_PATTERN.finditer(paragraph):
            
            # Если между курсором и найденными скобками есть обычный текст,
            # сохраняем его кусок без выделения
            # Например: "She {likes}" - кусок "She " (от 0 до "{")
            # Если скобки стоят вплотную к курсору (начало абзаца или "{a}{b}"),
            # пустой кусок не создаётся
            if match.start() > position:
                parts.append({
                    "text": paragraph[position:match.start()],
                    "accent": False
                })
            
            # Текст внутри скобок, без самих скобок (group(1))
            # strip() убирает пробелы по краям: "{ likes }" -> "likes"
            accent = match.group(1).strip()
            
            # Выделенный кусок сохраняется, только если в скобках есть текст
            # "{ }" после strip() пустой - такой кусок пропускается
            if accent:
                parts.append({
                    "text": accent,
                    "accent": True
                })
            
            # Курсор переносится за закрывающую скобку,
            # следующий обычный кусок начнётся отсюда
            position = match.end()
        
        # Добавляем остаток текста, когда все выделения (через ACCENT_PATTERN)
        # были проработаны и добавлены
        if position < len(paragraph):
            parts.append({
                "text": paragraph[position:],
                "accent": False
            })
        
        return parts
