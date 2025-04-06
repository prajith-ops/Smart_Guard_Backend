"""
URL configuration for DoorLock project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include,re_path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import routers

from django.views.generic import RedirectView

from .views import *


router=routers.DefaultRouter()
router.register('user',UserViewSet)
router.register('lock',LockViewSet)
router.register('userlockaccess',UserLockAccessViewSet)
router.register('sensordata',SensorDataViewSet)
router.register('alert',AlertViewSet)
router.register('log',LogViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path('api/',include(router.urls)),
    path('api/login/', LoginView.as_view(), name='login'),
    path('api/signup/', SignUpView.as_view(), name='signup'),
    path('api/lock/lockstatusupdate', LockStatusUpdateView.as_view(), name='lockstatusupdate'),
    path('__debug__/',include('debug_toolbar.urls')),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)