from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from english.forms import EnglishTaskCreateForm


class EnglishTaskCreateEndpoint(View):
    http_method_names = ["post"]
    
    def post(self, request):
        form = EnglishTaskCreateForm(request.POST)
        
        if form.is_valid():
            print(form.cleaned_data)
        else:
            print(form.errors.as_data())
        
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
