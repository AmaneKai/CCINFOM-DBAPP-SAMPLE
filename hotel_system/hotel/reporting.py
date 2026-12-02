"""Report-building functions for occupancy and revenue analytics."""
import calendar
from datetime import date
from decimal import Decimal

from .models import Booking, BookingStatus, Room


def percent_change(current_value, previous_value):
    return round(((current_value - previous_value) / previous_value) * 100, 1) if previous_value else None


def _attach_mom(rows, val_key, chg_key, as_pct=False):
    for i, row in enumerate(rows):
        prev = rows[i - 1][val_key] if i else None
        row[chg_key] = None if i == 0 else (percent_change(row[val_key], prev) if as_pct else round(row[val_key] - prev, 1))
    return rows


def _revenue_by_month(year):
    revenues, counts = [Decimal('0.00')] * 12, [0] * 12
    for b in Booking.objects.filter(check_in_date__year=year).exclude(status=BookingStatus.CANCELLED).only('check_in_date', 'check_out_date', 'booked_rate'):
        idx = b.check_in_date.month - 1
        revenues[idx] += b.nights * b.booked_rate
        counts[idx] += 1
    return list(zip(revenues, counts))


def build_occupancy_report(year):
    total_rooms = Room.objects.count()
    nights, counts = [0] * 12, [0] * 12
    for b in Booking.objects.filter(check_in_date__lt=date(year + 1, 1, 1), check_out_date__gt=date(year, 1, 1)).exclude(status=BookingStatus.CANCELLED).only('check_in_date', 'check_out_date'):
        if b.check_in_date.year == year:
            counts[b.check_in_date.month - 1] += 1
        for m in range(1, 13):
            m_start, m_end = date(year, m, 1), date(year + 1, 1, 1) if m == 12 else date(year, m + 1, 1)
            nights[m - 1] += max(0, (min(b.check_out_date, m_end) - max(b.check_in_date, m_start)).days)

    monthly_data = _attach_mom([
        {'month': calendar.month_abbr[m], 'bookings': counts[m - 1],
         'rate': round((nights[m - 1] / (total_rooms * calendar.monthrange(year, m)[1])) * 100, 1) if total_rooms else 0.0}
        for m in range(1, 13)
    ], 'rate', 'mom_change')
    peak = max(monthly_data, key=lambda r: r['rate'])
    return {
        'monthly_data': monthly_data, 'total_rooms': total_rooms,
        'avg_occupancy': round(sum(r['rate'] for r in monthly_data) / 12, 1),
        'peak_month': peak['month'], 'peak_rate': peak['rate'], 'total_bookings_year': sum(counts),
    }


def build_revenue_report(year):
    monthly_data = _attach_mom([
        {'month': calendar.month_abbr[m], 'revenue': rev, 'bookings': cnt}
        for m, (rev, cnt) in enumerate(_revenue_by_month(year), start=1)
    ], 'revenue', 'mom_growth', as_pct=True)
    total = sum((r['revenue'] for r in monthly_data), Decimal('0.00'))
    prior = sum((rev for rev, _ in _revenue_by_month(year - 1)), Decimal('0.00'))
    return {
        'monthly_data': monthly_data, 'total_revenue': total,
        'total_bookings': sum(r['bookings'] for r in monthly_data),
        'avg_monthly': total / 12, 'yoy_growth': percent_change(total, prior),
    }
