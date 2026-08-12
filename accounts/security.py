from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.http import HttpResponse


MAX_LOGIN_FAILURES = 5
LOCK_SECONDS = 15 * 60


def _key(username, suffix):
    return f"login:{username.lower()}:{suffix}"


class LockedLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        username = request.POST.get("username", "").strip()
        if username and cache.get(_key(username, "locked")):
            return HttpResponse("登录失败次数过多，请15分钟后重试。", status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        username = self.request.POST.get("username", "").strip()
        if username:
            failures_key = _key(username, "failures")
            failures = cache.get(failures_key, 0) + 1
            cache.set(failures_key, failures, LOCK_SECONDS)
            if failures >= MAX_LOGIN_FAILURES:
                cache.set(_key(username, "locked"), True, LOCK_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        username = self.request.POST.get("username", "").strip()
        cache.delete_many([_key(username, "failures"), _key(username, "locked")])
        return super().form_valid(form)
