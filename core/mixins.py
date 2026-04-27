from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class CoachRequiredMixin(LoginRequiredMixin):
    pass


class CreatorOrAdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    creator_field = 'created_by'

    def test_func(self):
        obj = self.get_object()
        user = self.request.user
        creator = getattr(obj, self.creator_field, None)
        return bool(user.is_authenticated and (user.is_admin or creator == user))
