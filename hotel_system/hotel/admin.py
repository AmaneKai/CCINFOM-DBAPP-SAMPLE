from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import Booking, Guest, Room, RoomType, Staff


class BookingInline(TabularInline):
    model, extra, fields = Booking, 0, ('guest', 'check_in_date', 'check_out_date', 'status')


@admin.register(RoomType)
class RoomTypeAdmin(ModelAdmin):
    list_display = ('type_code', 'type_name', 'base_rate')


@admin.register(Room)
class RoomAdmin(ModelAdmin):
    list_display, list_filter, inlines = ('room_number', 'room_type', 'floor', 'status'), ('status', 'room_type'), [BookingInline]


@admin.register(Guest)
class GuestAdmin(ModelAdmin):
    list_display, search_fields = ('guest_id', 'last_name', 'first_name', 'contact_number'), ('last_name', 'first_name')


@admin.register(Staff)
class StaffAdmin(ModelAdmin):
    list_display = ('staff_id', 'last_name', 'first_name', 'position')


@admin.register(Booking)
class BookingAdmin(ModelAdmin):
    list_display = ('booking_id', 'guest', 'room', 'check_in_date', 'check_out_date', 'booked_rate', 'status')
    list_filter = ('status',)
