

import re

from django.db.models import Prefetch

from english.models.english_task import EnglishTask
from english.models.theory import Theory
from english.models.theory_image import TheoryImage


class TheoryService:
    
    ACCENT_PATTERN = re.compile(r"\{([^{}]+)\}")
    PARAGRAPH_PATTERN = re.compile(r"\n\s*\n")
    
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
            task=self.task
        ).prefetch_related(
            Prefetch("images", queryset=TheoryImage.objects.order_by('order'))
        ).order_by("order")
        
        for theory in theories:
            items = self._get_theory_blocks(theory=theory)
            
            if items:
                blocks.append({"items": items})
        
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
