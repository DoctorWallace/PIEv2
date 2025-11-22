"""
Middleware personalizado para cambio de idioma dinámico
"""

from django.utils import translation
from django.conf import settings

class LanguageMiddleware:
    """Middleware that toggles language dynamically"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check whether a language parameter is present in the URL
        lang = request.GET.get('lang')
        
        if lang and lang in [code for code, name in settings.LANGUAGES]:
            # Activate the selected language
            translation.activate(lang)
            request.LANGUAGE_CODE = lang
        else:
            # Use the default language
            translation.activate(settings.LANGUAGE_CODE)
            request.LANGUAGE_CODE = settings.LANGUAGE_CODE
        
        response = self.get_response(request)
        
        # Ensure the language persists in the response
        response['Content-Language'] = translation.get_language()
        
        return response




