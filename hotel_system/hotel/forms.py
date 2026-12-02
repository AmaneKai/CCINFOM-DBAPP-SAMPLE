from django import forms

from .models import Booking, BookingStatus


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['guest', 'room', 'staff', 'check_in_date', 'check_out_date']
        widgets = {
            **{f: forms.Select(attrs={'class': 'form-select'}) for f in ('guest', 'room', 'staff')},
            **{f: forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}) for f in ('check_in_date', 'check_out_date')},
        }

    def clean(self):
        cleaned = super().clean() or {}
        room, check_in, check_out = cleaned.get('room'), cleaned.get('check_in_date'), cleaned.get('check_out_date')
        if not check_in or not check_out:
            return cleaned
        if check_out <= check_in:
            self.add_error('check_out_date', 'Check-out date must be after the check-in date.')
            return cleaned
        if room:
            qs = Booking.objects.filter(
                room=room, status__in=[BookingStatus.RESERVED, BookingStatus.CHECKED_IN],
                check_in_date__lt=check_out, check_out_date__gt=check_in,
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('room', 'This room is already booked for the selected dates.')
        return cleaned
