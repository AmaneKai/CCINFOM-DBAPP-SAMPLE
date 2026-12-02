from datetime import date, timedelta
from decimal import Decimal

from django.contrib.messages import get_messages
from django.test import Client, TestCase
from django.urls import reverse

from .forms import BookingForm
from .models import Booking, BookingStatus, Guest, Room, RoomStatus, RoomType, Staff
from .reporting import build_occupancy_report, build_revenue_report, percent_change


def make_room_type(code='STD', rate='1000.00'):
    return RoomType.objects.create(type_code=code, type_name='Standard', base_rate=Decimal(rate))


def make_room(rt, num='101', status=RoomStatus.AVAILABLE):
    return Room.objects.create(room_number=num, room_type=rt, floor=1, status=status)


def make_guest():
    return Guest.objects.create(last_name='Cruz', first_name='Ana', contact_number='0900000000')


def make_booking(room, guest, start, end, status=BookingStatus.RESERVED):
    return Booking.objects.create(guest=guest, room=room, check_in_date=start, check_out_date=end, status=status)


class BookingAndMathTests(TestCase):
    def setUp(self):
        self.rt = make_room_type(rate='1500.00')
        self.room = make_room(self.rt)
        self.guest = make_guest()

    def test_nights_total_cost_and_booked_rate_snapshot(self):
        b = make_booking(self.room, self.guest, date(2026, 1, 1), date(2026, 1, 4))
        self.assertEqual((b.nights, b.total_cost), (3, Decimal('4500.00')))
        self.assertEqual(make_booking(self.room, self.guest, date(2026, 1, 1), date(2026, 1, 1)).total_cost, Decimal('0.00'))

        self.rt.base_rate = Decimal('2200.00')
        self.rt.save()
        b.refresh_from_db()
        self.assertEqual((b.booked_rate, b.total_cost), (Decimal('1500.00'), Decimal('4500.00')))
        b.status = BookingStatus.COMPLETED
        b.save()
        b.refresh_from_db()
        self.assertEqual(b.booked_rate, Decimal('1500.00'))

    def test_percent_change_cases(self):
        for cur, prev, expected in [(100, 0, None), (100, None, None), (150, 100, 50.0), (50, 100, -50.0)]:
            with self.subTest(cur=cur, prev=prev):
                self.assertEqual(percent_change(cur, prev), expected)


class ReportingTests(TestCase):
    def setUp(self):
        self.rt = make_room_type(rate='1000.00')
        self.guest = make_guest()

    def test_revenue_report_math_exclusions_snapshot_and_queries(self):
        room = make_room(self.rt)
        empty = build_revenue_report(2026)
        self.assertEqual((empty['monthly_data'][0]['revenue'], empty['monthly_data'][0]['bookings']), (0, 0))
        self.assertIsNone(empty['monthly_data'][0]['mom_growth'])

        make_booking(room, self.guest, date(2026, 1, 1), date(2026, 1, 3))
        make_booking(room, self.guest, date(2026, 2, 1), date(2026, 2, 2))
        make_booking(room, self.guest, date(2026, 1, 5), date(2026, 1, 8), status=BookingStatus.CANCELLED)
        self.rt.base_rate = Decimal('2500.00')
        self.rt.save()

        with self.assertNumQueries(2):
            report = build_revenue_report(2026)
        self.assertEqual((report['total_revenue'], report['total_bookings']), (Decimal('3000.00'), 2))
        self.assertEqual((report['monthly_data'][0]['revenue'], report['monthly_data'][0]['bookings']), (Decimal('2000.00'), 1))
        self.assertIsNone(report['yoy_growth'])

    def test_occupancy_report_math_boundaries_exclusions_and_queries(self):
        self.assertEqual(build_occupancy_report(2026)['avg_occupancy'], 0.0)

        r1 = make_room(self.rt, '101')
        make_room(self.rt, '102')
        make_booking(r1, self.guest, date(2026, 3, 1), date(2026, 3, 4))
        make_booking(r1, self.guest, date(2026, 3, 10), date(2026, 3, 20), status=BookingStatus.CANCELLED)
        with self.assertNumQueries(2):
            rep = build_occupancy_report(2026)
        self.assertEqual((rep['monthly_data'][2]['rate'], rep['monthly_data'][2]['bookings']), (round((3 / 62) * 100, 1), 1))

        Room.objects.filter(room_number='102').delete()
        Booking.objects.all().delete()
        make_booking(r1, self.guest, date(2026, 3, 30), date(2026, 4, 3))
        make_booking(r1, self.guest, date(2026, 2, 1), date(2026, 3, 1))
        rep2 = build_occupancy_report(2026)
        self.assertEqual(rep2['monthly_data'][1]['rate'], 100.0)
        self.assertEqual(rep2['monthly_data'][2]['rate'], round((2 / 31) * 100, 1))
        self.assertEqual(rep2['monthly_data'][3]['rate'], round((2 / 30) * 100, 1))


class BookingFormTests(TestCase):
    def setUp(self):
        self.rt = make_room_type()
        self.r1 = make_room(self.rt, '101')
        self.r2 = make_room(self.rt, '102', status=RoomStatus.OCCUPIED)
        self.guest = make_guest()
        self.staff = Staff.objects.create(last_name='Reyes', first_name='Jon', position='Clerk')

    def _data(self, **kw):
        return {'guest': self.guest.pk, 'room': self.r1.pk, 'staff': self.staff.pk,
                'check_in_date': '2026-08-01', 'check_out_date': '2026-08-03', **kw}

    def test_date_range_and_overlap_validation(self):
        self.assertTrue(BookingForm(data=self._data()).is_valid())
        bad_dates = BookingForm(data=self._data(check_out_date='2026-08-01'))
        self.assertFalse(bad_dates.is_valid())
        self.assertIn('check_out_date', bad_dates.errors)

        make_booking(self.r1, self.guest, date(2026, 8, 2), date(2026, 8, 5), status=BookingStatus.RESERVED)
        overlap_res = BookingForm(data=self._data())
        self.assertFalse(overlap_res.is_valid())
        self.assertIn('room', overlap_res.errors)

        make_booking(self.r2, self.guest, date(2026, 8, 1), date(2026, 8, 4), status=BookingStatus.CHECKED_IN)
        overlap_in = BookingForm(data=self._data(room=self.r2.pk, check_in_date='2026-08-03', check_out_date='2026-08-05'))
        self.assertFalse(overlap_in.is_valid())
        self.assertIn('room', overlap_in.errors)
        self.assertTrue(BookingForm(data=self._data(room=self.r2.pk, check_in_date='2026-08-04', check_out_date='2026-08-06')).is_valid())

        r3 = make_room(self.rt, '103')
        make_booking(r3, self.guest, date(2026, 8, 1), date(2026, 8, 3), status=BookingStatus.CANCELLED)
        make_booking(r3, self.guest, date(2026, 8, 1), date(2026, 8, 3), status=BookingStatus.COMPLETED)
        self.assertTrue(BookingForm(data=self._data(room=r3.pk)).is_valid())


class WorkflowAndViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.rt = make_room_type(rate='1500.00')
        self.room = make_room(self.rt, '101')
        self.guest = make_guest()
        self.staff = Staff.objects.create(last_name='Reyes', first_name='Jon', position='Clerk')

    def _post_booking(self, start, end):
        return self.client.post(reverse('create_booking'), {
            'guest': self.guest.pk, 'room': self.room.pk, 'staff': self.staff.pk,
            'check_in_date': start, 'check_out_date': end,
        })

    def test_create_booking_room_status_rules(self):
        self.assertRedirects(self._post_booking('2026-08-10', '2026-08-12'), reverse('dashboard'))
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, RoomStatus.RESERVED)

        self.room.status = RoomStatus.OCCUPIED
        self.room.save()
        make_booking(self.room, self.guest, date(2026, 8, 1), date(2026, 8, 3), status=BookingStatus.CHECKED_IN)
        self.assertRedirects(self._post_booking('2026-08-20', '2026-08-22'), reverse('dashboard'))
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, RoomStatus.OCCUPIED)

    def test_check_in_and_check_out_guards_and_room_updates(self):
        self.room.status = RoomStatus.RESERVED
        self.room.save()
        b1 = make_booking(self.room, self.guest, date(2026, 8, 1), date(2026, 8, 3), status=BookingStatus.RESERVED)

        resp_block_out = self.client.post(reverse('check_out', args=[b1.pk]), follow=True)
        self.assertTrue(any('cannot be checked out' in str(m) for m in get_messages(resp_block_out.wsgi_request)))

        self.assertRedirects(self.client.post(reverse('check_in', args=[b1.pk])), reverse('dashboard'))
        b1.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual((b1.status, self.room.status), (BookingStatus.CHECKED_IN, RoomStatus.OCCUPIED))

        b2 = make_booking(self.room, self.guest, date(2026, 8, 10), date(2026, 8, 12), status=BookingStatus.RESERVED)
        self.assertRedirects(self.client.post(reverse('check_out', args=[b1.pk])), reverse('dashboard'))
        b1.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual((b1.status, self.room.status), (BookingStatus.COMPLETED, RoomStatus.RESERVED))

        resp_block_in = self.client.post(reverse('check_in', args=[b1.pk]), follow=True)
        self.assertTrue(any('cannot be checked in' in str(m) for m in get_messages(resp_block_in.wsgi_request)))

        b2.status = BookingStatus.CHECKED_IN
        b2.save()
        self.room.status = RoomStatus.OCCUPIED
        self.room.save()
        self.assertRedirects(self.client.post(reverse('check_out', args=[b2.pk])), reverse('dashboard'))
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, RoomStatus.AVAILABLE)

    def test_cancel_booking_guards_and_room_updates(self):
        self.room.status = RoomStatus.RESERVED
        self.room.save()
        b1 = make_booking(self.room, self.guest, date(2026, 8, 1), date(2026, 8, 3), status=BookingStatus.RESERVED)
        b2 = make_booking(self.room, self.guest, date(2026, 8, 10), date(2026, 8, 12), status=BookingStatus.RESERVED)

        self.client.post(reverse('cancel_booking', args=[b1.pk]))
        b1.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual((b1.status, self.room.status), (BookingStatus.CANCELLED, RoomStatus.RESERVED))

        self.client.post(reverse('cancel_booking', args=[b2.pk]))
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, RoomStatus.AVAILABLE)

        self.room.status = RoomStatus.OCCUPIED
        self.room.save()
        active = make_booking(self.room, self.guest, date(2026, 9, 1), date(2026, 9, 3), status=BookingStatus.CHECKED_IN)
        future = make_booking(self.room, self.guest, date(2026, 9, 10), date(2026, 9, 12), status=BookingStatus.RESERVED)

        self.client.post(reverse('cancel_booking', args=[future.pk]))
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, RoomStatus.OCCUPIED)

        resp_block = self.client.post(reverse('cancel_booking', args=[active.pk]), follow=True)
        active.refresh_from_db()
        self.assertEqual(active.status, BookingStatus.CHECKED_IN)
        self.assertTrue(any('cannot be cancelled' in str(m) for m in get_messages(resp_block.wsgi_request)))

    def test_dashboard_metrics_and_report_pages(self):
        make_room(self.rt, '102', status=RoomStatus.RESERVED)
        make_room(self.rt, '103', status=RoomStatus.OCCUPIED)
        month_start = date.today().replace(day=1)
        make_booking(self.room, self.guest, month_start, month_start + timedelta(days=2), status=BookingStatus.COMPLETED)
        make_booking(self.room, self.guest, month_start + timedelta(days=5), month_start + timedelta(days=10), status=BookingStatus.CANCELLED)

        dash = self.client.get(reverse('dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.context['available_rooms'], 1)
        self.assertEqual((dash.context['mtd_revenue'], dash.context['mtd_bookings'], dash.context['avg_stay']), (Decimal('3000.00'), 1, 2.0))

        for name in ('revenue_report', 'occupancy_report'):
            resp = self.client.get(reverse(name), {'year': '2026'})
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'id="report-content"')
            self.assertContains(resp, 'downloadReportPdf')
        self.assertEqual(self.client.get(reverse('revenue_report'), {'year': 'not-a-year'}).status_code, 200)
