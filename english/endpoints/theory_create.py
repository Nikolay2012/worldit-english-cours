"""

"""

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from WorldIT.decorators import required_type
from english.forms import TheoryCreateForm
from english.services.theory import TheoryService


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class EnglishTheoryCreateEndpoint(View):
    http_method_names = ["post"]
    
    def post(self, request):
        
        form = TheoryCreateForm(
            request.POST, 
            request.FILES
        )
        
        if not form.is_valid():
            print(form.errors.as_data())
            messages.error(
                request=request,
                message=self._get_form_error(form=form)
            )
            
            return redirect(self._get_back_url(request=request))
        
        theory = TheoryService(
            task=form.cleaned_data["task"]
        ).create(
            title=form.cleaned_data["title"],
            text=form.cleaned_data["text"],
            images=form.cleaned_data["images"]
        )
        
        messages.success(request, "Блок теорії додано")
        
        return redirect(theory.task.get_absolute_url())
    
    def _get_form_error(self, form: TheoryCreateForm) -> str:
        
        for errors in form.errors.values():
            return errors[0]
        
        return "Не вдалося додати блок теорії"
    
    def _get_back_url(self, request) -> str:
        
        url = request.META.get("HTTP_REFERER")
        
        if url and url_has_allowed_host_and_scheme(
            url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return url
        
        return reverse("all_courses")
