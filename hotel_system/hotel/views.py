from datetime import date

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import floatformat

from .forms import BookingForm
from .models import Booking, BookingStatus, Room, RoomStatus
from .reporting import build_occupancy_report, build_revenue_report


def _peso(amount): return f'₱{floatformat(amount, 0)}'


def _sync_room_status(room, booking_id):
    has_reserved = Booking.objects.filter(room=room, status=BookingStatus.RESERVED).exclude(booking_id=booking_id).exists()
    room.status = RoomStatus.RESERVED if has_reserved else RoomStatus.AVAILABLE
    room.save()


def _transition(request, booking_id, expected, new_status, action, update_room):
    if request.method != 'POST':
        return redirect('dashboard')
    with transaction.atomic():
        booking = get_object_or_404(Booking.objects.select_related('room'), booking_id=booking_id)
        if booking.status != expected:
            messages.error(request, f'Booking #{booking.booking_id} cannot be {action} because it is {booking.status}.')
            return redirect('dashboard')
        booking.status = new_status
        booking.save()
        update_room(booking)
    messages.success(request, f'Booking #{booking.booking_id} {action}.')
    return redirect('dashboard')


def dashboard(request):
    today, total = date.today(), Room.objects.count()
    occupied = Room.objects.filter(status=RoomStatus.OCCUPIED).count()
    available = Room.objects.filter(status=RoomStatus.AVAILABLE).count()
    rate = round((occupied / total) * 100, 1) if total else 0
    mtd = list(Booking.objects.filter(check_in_date__year=today.year, check_in_date__month=today.month).exclude(status=BookingStatus.CANCELLED))
    mtd_rev = sum((b.total_cost for b in mtd), 0)
    avg_stay = round(sum(b.nights for b in mtd) / len(mtd), 1) if mtd else 0

    return render(request, 'dashboard.html', {
        'bookings': Booking.objects.select_related('guest', 'room').order_by('-check_in_date')[:20],
        'occupancy_rate': rate, 'occupied_now': occupied, 'total_rooms': total,
        'available_rooms': available, 'mtd_revenue': mtd_rev, 'mtd_bookings': len(mtd), 'avg_stay': avg_stay,
        'kpi_cards': [
            {'label': 'Occupancy rate', 'value': f'{rate}%', 'sub': f'{occupied} / {total} rooms occupied'},
            {'label': 'Revenue (MTD)', 'value': _peso(mtd_rev), 'sub': f'{len(mtd)} bookings this month'},
            {'label': 'Avg. stay length', 'value': avg_stay, 'sub': 'nights'},
            {'label': 'Available rooms', 'value': available, 'sub': 'ready to book'},
        ],
    })


def create_booking(request):
    form = BookingForm(request.POST or None)
    if request.method != 'POST' or not form.is_valid():
        return render(request, 'create_booking.html', {'form': form})
    with transaction.atomic():
        booking = form.save(commit=False)
        booking.status = BookingStatus.RESERVED
        booking.save()
        if booking.room.status == RoomStatus.AVAILABLE:
            booking.room.status = RoomStatus.RESERVED
            booking.room.save()
    messages.success(request, f'Booking #{booking.booking_id} created.')
    return redirect('dashboard')


def check_in(request, booking_id):
    return _transition(request, booking_id, BookingStatus.RESERVED, BookingStatus.CHECKED_IN, 'checked in', lambda b: (setattr(b.room, 'status', RoomStatus.OCCUPIED), b.room.save()))


def check_out(request, booking_id):
    if request.method != 'POST':
        booking = get_object_or_404(Booking.objects.select_related('guest', 'room'), booking_id=booking_id)
        if booking.status != BookingStatus.CHECKED_IN:
            messages.error(request, f'Booking #{booking.booking_id} cannot be checked out because it is {booking.status}.')
            return redirect('dashboard')
        return render(request, 'check_out.html', {'booking': booking, 'nights': booking.nights, 'total': booking.total_cost})
    return _transition(request, booking_id, BookingStatus.CHECKED_IN, BookingStatus.COMPLETED, 'checked out', lambda b: _sync_room_status(b.room, b.booking_id))


def cancel_booking(request, booking_id):
    return _transition(request, booking_id, BookingStatus.RESERVED, BookingStatus.CANCELLED, 'cancelled', lambda b: b.room.status != RoomStatus.OCCUPIED and _sync_room_status(b.room, b.booking_id))


def _render_report(request, slug, build_fn, spec):
    raw = request.GET.get('year', '')
    year = int(raw) if raw.isdigit() else date.today().year
    report = build_fn(year)
    cfg = spec(year, report)
    cfg['chart_config'].update(elementId='reportChart', labels=[m['month'] for m in report['monthly_data']])
    return render(request, 'report.html', {
        'year': year, 'available_years': [date.today().year - 1, date.today().year],
        'report_title': f'{slug.title()} Analytics {year}', 'pdf_filename': f'{slug}_report_{year}.pdf',
        'chart_heading': f'Monthly {slug} trend', **report, **cfg,
    })


def occupancy_report(request):
    return _render_report(request, 'occupancy', build_occupancy_report, lambda year, r: {
        'metric_heading': 'Occupancy rate', 'change_heading': 'MoM change', 'change_suffix': ' pts',
        'kpi_cards': [
            {'label': f'Average occupancy ({year})', 'value': f"{r['avg_occupancy']}%"},
            {'label': 'Peak month', 'value': r['peak_month'], 'sub': f"{r['peak_rate']}% occupancy"},
            {'label': f'Total bookings ({year})', 'value': r['total_bookings_year']},
        ],
        'table_rows': [{'month': m['month'], 'metric': f"{m['rate']}%", 'bookings': m['bookings'], 'change': m['mom_change']} for m in r['monthly_data']],
        'chart_config': {'data': [m['rate'] for m in r['monthly_data']], 'label': 'Occupancy rate (%)', 'borderColor': '#0891b2', 'backgroundColor': 'rgba(8, 145, 178, 0.1)', 'maxValue': 100, 'unit': 'percent'},
    })


def revenue_report(request):
    def spec(year, r):
        yoy = r['yoy_growth']
        yoy_card = (
            {'label': 'Year-over-year growth', 'value': f"{'▲' if yoy >= 0 else '▼'} {yoy}%", 'value_class': 'trend-up' if yoy >= 0 else 'trend-down'}
            if yoy is not None else {'label': 'Year-over-year growth', 'value': 'No prior year data', 'value_class': 'kpi-sub'}
        )
        return {
            'metric_heading': 'Revenue', 'change_heading': 'MoM growth', 'change_suffix': '%',
            'kpi_cards': [{'label': f'Total revenue ({year})', 'value': _peso(r['total_revenue'])}, {'label': 'Avg. monthly revenue', 'value': _peso(r['avg_monthly'])}, yoy_card],
            'table_rows': [{'month': m['month'], 'metric': _peso(m['revenue']), 'bookings': m['bookings'], 'change': m['mom_growth']} for m in r['monthly_data']],
            'chart_config': {'data': [float(m['revenue']) for m in r['monthly_data']], 'label': 'Revenue (₱)', 'borderColor': '#2563eb', 'backgroundColor': 'rgba(37, 99, 235, 0.1)', 'unit': 'peso'},
        }
    return _render_report(request, 'revenue', build_revenue_report, spec)
