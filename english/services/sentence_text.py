"""
Общие функции для работы с текстом предложений «Речень»

Используются при импорте csv (SentenceImporter), в сервисе предложений (SentenceStepService)
и при прохождении, чтобы предложение везде разбиралось и собиралось одинаково

Регулярные выражения:
-APOSTROPHES_PATTERN - «неправильные» апострофы: ` ’ ‘
-TOKEN_PATTERN - один токен: слово или отдельный знак препинания
-SPACE_BEFORE_PUNCTUATION_PATTERN - пробел перед знаком препинания . , ! ? ; :
"""

import re


APOSTROPHES_PATTERN = re.compile(r"[`’‘]")
TOKEN_PATTERN = re.compile(r"[^\W_]+(?:['-][^\W_]+)*|[^\w\s]")
SPACE_BEFORE_PUNCTUATION_PATTERN = re.compile(r" ([.,!?;:])")


def normalize_spaces(text: str) -> str:
    """
    Убирает лишние пробелы
    
    - пробелы, табуляции и переносы строк по краям удаляются
    - несколько пробелов подряд внутри текста заменяются одним
    
    Пример: "  I   like\\tcats " -> "I like cats"
    """
    
    return " ".join(text.split())


def normalize_sentence(text: str) -> str:
    """
    Приводит предложение к единому виду перед разбором
    
    - заменяет апострофы ` ’ ‘ на обычный '
    (в текстах из Word и Google Docs апострофы часто «типографские»,
    и без замены "don’t" и "don't" считались бы разными словами)
    - убирает лишние пробелы (normalize_spaces)
    
    Пример: "I  don’t know" -> "I don't know"
    """
    
    return normalize_spaces(
        APOSTROPHES_PATTERN.sub("'", text)
    )


def tokenize(text: str) -> list[str]:
    """
    Разбивает предложение на токены: слова и отдельные знаки препинания
    
    Слово:
    - буквы и цифры, без подчёркивания ([^\\W_]+)
    - слова, соединённые апострофом или дефисом, остаются одним токеном: don't, well-known
    Знак препинания:
    - любой одиночный символ, который не буква, не цифра и не пробел: , . ! ? ( ) и т. д.
    - дефис, стоящий отдельно между пробелами, тоже становится знаком
    
    Пробелы в токены не попадают
    
    Пример: "I don't like well-known places, OK?"
    -> ["I", "don't", "like", "well-known", "places", ",", "OK", "?"]
    """
    
    return TOKEN_PATTERN.findall(text)


def join_tokens(tokens: list[str]) -> str:
    """
    Собирает предложение обратно из токенов
    
    - соединяет токены через пробел
    - убирает пробел перед . , ! ? ; :
    
    Обратная операция к tokenize для обычных предложений
    Пробелы вокруг других знаков (дефис, скобки, кавычки) не убираются
    
    Пример: ["Hello", ",", "world", "!"] -> "Hello, world!"
    """
    
    return SPACE_BEFORE_PUNCTUATION_PATTERN.sub(
        r"\1", " ".join(tokens)
    )
