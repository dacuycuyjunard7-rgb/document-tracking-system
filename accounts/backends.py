from django.contrib.auth.backends import ModelBackend


class LockoutBackend(ModelBackend):
    """Lab 41: a locked account cannot log in, even with the right password."""
    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and not user.is_locked()
