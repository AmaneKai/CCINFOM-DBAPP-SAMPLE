from django.contrib import admin
from django.urls import path

from hotel import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('booking/new/', views.create_booking, name='create_booking'),
    path('booking/<int:booking_id>/checkin/', views.check_in, name='check_in'),
    path('booking/<int:booking_id>/checkout/', views.check_out, name='check_out'),
    path('booking/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('reports/occupancy/', views.occupancy_report, name='occupancy_report'),
    path('reports/revenue/', views.revenue_report, name='revenue_report'),
]
