from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        from .papeis import sincronizar_papeis

        # 'core' é o último app de INSTALLED_APPS: quando o post_migrate dele dispara, as permissões
        # de todos os apps de domínio já foram criadas pelo django.contrib.auth.
        post_migrate.connect(sincronizar_papeis, sender=self, dispatch_uid='core.sincronizar_papeis')
