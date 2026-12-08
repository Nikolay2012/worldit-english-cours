"""

"""

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.decorators import method_decorator
from WorldIT.decorators import required_type
from django.views import View
from english.services.create_task import CreateTaskService

from english.forms import EnglishTaskCreateForm


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class EnglishTaskCreateEndpoint(View):
    http_method_names = ["post"]
    
    def post(self, request):
        print(request.POST)
        
        form = EnglishTaskCreateForm(request.POST)
        
        print(form.is_bound)
        
        if not form.is_valid():
            messages.error(
                request=request, 
                message="Не вдалося створити завдання"
            )
            
            return redirect(
                self._get_back_url(request=request)
            )
        
        CreateTaskService().create(
            lesson=form.cleaned_data['lesson'],
            task_type=form.cleaned_data['type'],
            name=form.cleaned_data['name'],
            block=form.cleaned_data['block']
        )
        
        messages.success(request, "Завдання створено")
        
        return redirect(self._get_back_url(request))
    
    def _get_back_url(self, request):
        url = request.META.get("HTTP_REFERER")
        
        if url and url_has_allowed_host_and_scheme(
            url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return url
        
        return reverse("all_courses")
