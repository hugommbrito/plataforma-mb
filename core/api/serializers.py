from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.fields import get_error_detail


class ValidacaoDoModelMixin:
    """Roda model.full_clean() antes de gravar, para a API aplicar as mesmas regras do admin.

    As regras de negócio ficam no model (clean() e validators dos campos); o serializer só monta a
    instância. Erros do model voltam como 400 no formato {campo: [mensagens]}.
    Uso: class XSerializer(ValidacaoDoModelMixin, serializers.ModelSerializer). Não trata M2M
    (nenhum model do projeto tem).
    """

    def _gravar(self, instancia):
        try:
            instancia.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(get_error_detail(exc)) from exc
        instancia.save()
        return instancia

    def create(self, validated_data):
        return self._gravar(self.Meta.model(**validated_data))

    def update(self, instancia, validated_data):
        for campo, valor in validated_data.items():
            setattr(instancia, campo, valor)
        return self._gravar(instancia)
