"""
URL configuration for test1 project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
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
from django.urls import path, include
from app01 import views
from  test1 import  settings
from django.conf.urls.static import static
urlpatterns = [
    path("", views.login, name="login"),
    path("logout/", views.login, name='logout'),
    path("login/", views.login, name="login"),
    path("register/", views.register, name="register"),
    path("index/",views.index,name="index"),
    path("sendemail/",views.sendemail,name="sendemail"),
    path("forgot_password/",views.forgot_password,name="forgot_password"),
    path("play/<int:cameraid>/", views.play_video, name="play_video"),
    path("camera/create/",views.create_camera,name="create_camera"),
    path("delete_camera/<int:cameraid>/",views.delete_camera,name='delete_camera'),
    path('camera/update/<int:camera_id>/', views.update_camera, name='update_camera'),
    path("get-random-video-url/",views.get_random_video_url),
    path('create_road/<int:roadId>',views.create_road,name='create_road'),
    path('delete_road/<int:roadId>',views.delete_road,name="delete_road"),
    path('update_road/<int:roadId>',views.update_road,name='update_road'),
    path('load_data/',views.load_data,name='upload_road'),
    path('shortest_path/', views.shortest_path, name='shortest_path'),
    path('getRoads/', views.get_roads, name='get_roads'),
    path('create_Entrance/',views.create_Entrance,name='create_Entrance'),
    path('create_End/', views.create_End, name='create_Entrance'),
    path('update_Entrance/<int:entranceId>', views.update_Entrance, name='update_Entrance'),
    path('update_End/<int:endId>', views.update_End, name='update_End'),
path('delete_Entrance/<int:entranceId>', views.delete_Entrance, name='delete_Entrance'),
path('delete_End/<int:endId>', views.delete_End, name='delete_End'),
path("cars/", views.car_list, name="car_list"),
    path('camera/process_model/',views.process_model,name='process_model'),
    path('camera/vehicle_stats/',views.vehicle_fenlei,name='vehicle_fenlei'),
    path('get_events/',views.get_events,name='get_events'),
path('car_detail/', views.car_detail, name='car_detail'),
path('get_flow_data/', views.get_flow_data, name='get_flow_data'),
path('searchCars/',views.searchCars,name='searchCars'),
path('get_appointments/',views.get_appointments,name='get_appointments'),
path('get_appointment_details/',views.get_appointment_details,name='get_appointment_details'),
path('get_event_details/',views.get_event_details,name='get_event_details'),



path('api/data/', views.get_case_trend_data, name='get_case_trend_data'),
    path('get_vehicle_data/', views.get_vehicle_data, name='get_vehicle_data'),
    path('get_congestion_data/', views.get_congestion_data, name='get_congestion_data'),
    path('get_event_stats/', views.get_event_stats, name='get_event_stats'),
path('login/', views.login, name='login'),
path('index/', views.index, name='index'),  # 配置 index 页面
path('ui/', views.ui, name='ui'),  # 配置 index 页面
path('api/get_internal_path/', views.get_internal_path, name='get_internal_path'),  # 配置 index 页面

]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
