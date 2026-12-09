"""
Эндпоинт удаления одного предложения задания типа "Речення"

Маршрут:
POST, name="english:api:api_delete_sentence" (task_id, step_id в адресе)
Адрес передаётся клиенту в upload_csv_modal.html через data-delete-sentence-url

Доступ - admin

Используется в модалке списка речень (upload_csv_modal):
кнопка корзины у предложения -> подтверждение -> «Видалити»
Удаление выполняется сразу, без кнопки «Зберегти»
(в боковой панели «Список речень» удаление идёт пачкой через SentencesBatchEndpoint)

Тело запроса не нужно: задание и предложение берутся из адреса

Работу выполняет SentenceStepService.delete():
-проверяет, что предложение есть в этом задании
-не даёт удалить последнее предложение задания
-удаляет шаг вместе с предложением, токенами и ответами студентов
-пересчитывает прогресс студентов по заданию

Ответы:
-200 - {"ok": True, "data": список предложений задания после удаления}
-404 - {"ok": False, "error": "..."} - задание или предложение не найдено
-400 - {"ok": False, "error": "..."} - попытка удалить последнее предложение задания
"""

from django.http import HttpRequest, JsonResponse
from django.views import View

from django.utils.decorators import method_decorator
from WorldIT.decorators import required_type
from english.services.exceptions import NotFoundError, ValidationError
from english.services.sentence_steps import SentenceStepService


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class SentenceDeleteEndpoint(View):
    http_method_names = ["post"]
    
    def post(
            self, 
            request: HttpRequest, 
            task_id: int, 
            step_id: int
        ) -> JsonResponse:
        
        try:
            sentences_list = SentenceStepService().delete(
                task_id=task_id,
                step_id=step_id
            )
        except NotFoundError as error:
            return JsonResponse(
                {"ok": False, "error": error.message},
                status=404
            )
        except ValidationError as error:
            return JsonResponse(
                {"ok": False, "error": error.message},
                status=400
            )
        
        return JsonResponse(
            {"ok": True, "data": sentences_list},
            status=200
        )
