"""
Миксин контекста страницы задания типа "Слова"

Подключается к EnglishTaskView и вызывается через ._get_type_context(),
когда у задания код типа "words" (type.code)

Возвращает данные для шаблонов - метод ._get_words_context(has_steps):
-can_edit_words - персонал (admin) через self._is_staff():
    -True - в боковой панели «Список слів» можно редактировать, создавать и удалять слова
    -False - панель только с прогрессом по словам
-can_open_words_list - показывать ли кнопку «Список слів» (есть шаги)
-import_title, import_text - заголовок и абзацы режима загрузки
-default_title, default_description - заголовок и описание модалки загрузки
-delete_confirm_text - текст подтверждения удаления списка слов

Тексты пока захардкожены, позже они будут приходить из настроек задания
"""

from english.views.task.mixins.base import TaskContentBase


class WordsTaskContentMixin(TaskContentBase):
    
    def _get_words_context(self, has_steps: bool):
        
        return {
            "can_edit_words": self._is_staff(),
            "can_open_words_list": has_steps,
            "import_title": "Завантажте список слів",
            "import_text": ["Завантажте документ зі списком слів."],
            "default_title": "Завантаження списку слів",
            "default_description": "Завантажте документ зі списком слів для цього уроку.",
            "delete_confirm_text": "Усі слова, переклади та зображення цього завдання буде видалено. Цю дію не можна скасувати."
        }
