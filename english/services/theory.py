"""
Сервис теории задания (панель «Допомога» на странице задания)

Теория заполняется только через админку:
-Theory - блок теории задания: заголовок (title), текст (text), порядок (order)
-TheoryImage - картинки блока теории

Использование:
TheoryService(task).get_blocks() - список блоков теории для шаблона панели

Что возвращает .get_blocks():
[
    {"items": [элементы первого блока Theory]},
    {"items": [элементы второго блока Theory]},
    ...
]
Блоки идут по полю order
Блок, в котором нет ни заголовка, ни текста, ни картинок, не попадает в список

Элементы одного блока - метод ._get_theory_blocks(), в таком порядке:
-{"type": "title", "text": "..."} - заголовок, если он не пустой
-{"type": "text", "parts": [...]} - по одному элементу на каждый абзац текста
-{"type": "image", "src": "...", "alt": "..."} - по одному элементу на каждую картинку,
alt - заголовок блока

Абзацы - метод ._split_paragraphs():
-абзацы разделяются пустой строкой (PARAGRAPH_PATTERN)
-переносы строк Windows (\\r\\n) приводятся к \\n
-внутри абзаца переносы строк и лишние пробелы заменяются одним пробелом,
поэтому абзац на странице - это одна строка
-пустые абзацы пропускаются

Выделение текста - метод ._get_parts():
-выделенный фрагмент пишется в фигурных скобках: "She {likes} cats"
-абзац разбивается на части по порядку:
[{"text": "She ", "accent": False}, {"text": "likes", "accent": True}, {"text": " cats", "accent": False}]
-пробелы внутри скобок по краям убираются: "{ likes }" -> "likes"
-пустые скобки "{ }" пропускаются
-вложенные скобки не поддерживаются: в выделении не может быть { и }
-на клиенте части с accent = True показываются цветом акцента (.is-accent)

Сервис только читает данные, ничего не изменяет
"""

import re

from django.db import transaction
from django.db.models.aggregates import Max

from english.models.english_task import EnglishTask
from english.models.theory import Theory
from english.models.theory_image import TheoryImage


class TheoryService:
    
    ACCENT_PATTERN = re.compile(r"\{([^{}]+)\}")
    PARAGRAPH_PATTERN = re.compile(r"\n\s*\n")
    
    def __init__(self, task: EnglishTask):
        self.task = task
    
    def create(
            self,
            title: str,
            text: str,
            images: list
        ) -> Theory:
        
        with transaction.atomic():
            task = EnglishTask.objects.select_for_update().get(
                pk=self.task.pk
            )
            
            theory = Theory.objects.create(
                task=self.task,
                title=title,
                text=text,
                order=self._get_next_order(task=self.task)
            )
            
            TheoryImage.objects.bulk_create([
                TheoryImage(
                    theory=theory,
                    image=image,
                    order=order
                ) for order, image in enumerate(images)
            ])
        
        return theory
    
    def _get_next_order(self, task: EnglishTask) -> int:
        
        last_order = Theory.objects.filter(
            task=task
        ).aggregate(
            last_order=Max("order")
        )["last_order"]
        
        return 0 if last_order is None else last_order + 1
    
    def get_blocks(self) -> list[dict]:
        
        blocks = []
        
        for theory in Theory.objects.filter(
            task=self.task
        ).order_by("order"):
            items = self._get_theory_blocks(theory=theory)
            
            if items:
                blocks.append({"items": items})
        
        return blocks
    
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
