from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.update_profile, name='update_profile'),
    path('change-password/', views.change_password, name='change_password'),

    # Admin
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/drivers/', views.admin_drivers, name='admin_drivers'),
    path('admin-panel/drivers/add/', views.admin_add_driver, name='admin_add_driver'),
    path('admin-panel/drivers/delete/<int:driver_id>/', views.admin_delete_driver, name='admin_delete_driver'),
    path('admin-panel/bookings/', views.admin_bookings, name='admin_bookings'),
    path('admin-panel/bookings/<int:booking_id>/', views.admin_booking_detail, name='admin_booking_detail'),
    path('admin-panel/search/', views.admin_search, name='admin_search'),
    path('admin-panel/reports/', views.admin_reports, name='admin_reports'),
    path('admin-panel/driver-responses/', views.admin_driver_responses, name='admin_driver_responses'),

    # Driver
    path('driver/dashboard/', views.driver_dashboard, name='driver_dashboard'),
    path('driver/bookings/', views.driver_bookings, name='driver_bookings'),
    path('driver/bookings/<int:booking_id>/update/', views.driver_update_booking, name='driver_update_booking'),
    path('driver/search/', views.driver_search, name='driver_search'),
    path('driver/reports/', views.driver_reports, name='driver_reports'),
]
