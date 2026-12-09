

from english.views.task.mixins.base import TaskContentBase


class ExceptTaskContentMixin(TaskContentBase):
    
    def _get_except_context(self, has_steps: bool):

        return {
            "can_import": False,
            "import_title": "Цей тип завдань не налаштований",
            "import_text": [
                "Даний тип завдань не налаштований та сервер не може забезпечити його роботу.",
                "Очікуйте налаштування цього типу завдань, після чого буде доступна ",
                "можливість його завантаження та проходження.",
            ],
        }
