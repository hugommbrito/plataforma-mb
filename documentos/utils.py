from django.apps import apps
from django.contrib.contenttypes.fields import GenericRelation


def modelos_documentaveis():
    """Models que aceitam documentos, isto é, os que declaram GenericRelation(Documento).

    Fonte única para o form do admin e o endpoint AJAX (e, na nova UI, para a API e a análise
    por IA). Um model novo com essa relação passa a valer sem alteração manual.
    """
    from .models import Documento

    modelos = [
        model for model in apps.get_models()
        if any(
            isinstance(field, GenericRelation) and field.related_model is Documento
            for field in model._meta.get_fields()
        )
    ]
    modelos.sort(key=lambda m: m._meta.verbose_name)
    return modelos
