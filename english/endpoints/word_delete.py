"""
отдельный эндпоинт для удаления слов из модалки upload_csv_moda
"""

from django.http import HttpRequest, JsonResponse
from django.views import View

from django.utils.decorators import method_decorator
from WorldIT.decorators import required_type
from english.services.exceptions import NotFoundError, ValidationError
from english.services.word_steps import WordStepService


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class WordDeleteEndpoint(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, task_id: int, step_id: int) -> JsonResponse:
        
        try:
            words_list = WordStepService().delete(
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
            {"ok": True, "data": words_list},
            status=200
        )
