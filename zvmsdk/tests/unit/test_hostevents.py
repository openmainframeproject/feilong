#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2026 IBM Corp.
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

import mock
import threading
import time
import unittest

from zvmsdk import hostevents


def _wait_for(condition, seconds=5):
    deadline = time.time() + seconds
    while not condition() and time.time() < deadline:
        time.sleep(0.05)
    return condition()


class ParseEventLineTestCase(unittest.TestCase):

    def test_logon(self):
        self.assertEqual(
            ('LOGON', 'LINUX001'),
            hostevents.parse_event_line(
                'EVENT LOGON    userid=linux001 type=0\n'))

    def test_logoff(self):
        self.assertEqual(
            ('LOGOFF', 'LINUX001'),
            hostevents.parse_event_line(
                'EVENT LOGOFF   userid=LINUX001 type=1'))

    def test_invalid_lines(self):
        for line in ('', 'INFO: Listening', 'EVENT LOGON userid=TOOLONGID1 '
                     'type=0', 'EVENT OTHER userid=A type=0',
                     'EVENT LOGON userid=A;rm type=0',
                     'STATUS SUBSCRIBED'):
            self.assertIsNone(hostevents.parse_event_line(line))


class ParseStatusLineTestCase(unittest.TestCase):

    def test_status_lines(self):
        for status in ('SUBSCRIBED', 'UNSUBSCRIBED', 'EVENT_LOST'):
            self.assertEqual(
                status, hostevents.parse_status_line('STATUS %s\n' % status))

    def test_invalid_lines(self):
        for line in ('', 'STATUS', 'STATUS OTHER', 'STATUS SUBSCRIBED now',
                     'EVENT LOGON userid=A type=0', 'status subscribed'):
            self.assertIsNone(hostevents.parse_status_line(line))


class HostEventMonitorTestCase(unittest.TestCase):

    def setUp(self):
        self.monitor = hostevents.HostEventMonitor(
            cmd=['true'], restart_delay=3600)
        # Pretend the thread already runs so get_events does not start smcli
        self.monitor._thread = threading.current_thread()
        self.addCleanup(self.monitor.stop)

    def _active(self):
        self.monitor._active = True

    def test_no_since_returns_last_seq_only(self):
        self._active()
        self.monitor._add_event('LOGON', 'A')
        res = self.monitor.get_events()
        self.assertEqual([], res['events'])
        self.assertEqual(self.monitor._seq, res['last_seq'])
        self.assertFalse(res['missed'])

    def test_events_since(self):
        self._active()
        start = self.monitor._seq
        self.monitor._add_event('LOGON', 'A')
        self.monitor._add_event('LOGOFF', 'B')
        res = self.monitor.get_events(since=start)
        self.assertEqual(['A', 'B'], [e['userid'] for e in res['events']])
        self.assertEqual(start + 2, res['last_seq'])
        self.assertFalse(res['missed'])
        res = self.monitor.get_events(since=res['last_seq'])
        self.assertEqual([], res['events'])
        self.assertFalse(res['missed'])

    def test_missed_when_buffer_overflow(self):
        monitor = hostevents.HostEventMonitor(
            cmd=['true'], buffer_size=2, restart_delay=3600)
        self.addCleanup(monitor.stop)
        monitor._thread = threading.current_thread()
        monitor._active = True
        start = monitor._seq
        for i in range(5):
            monitor._add_event('LOGON', 'A%d' % i)
        res = monitor.get_events(since=start)
        self.assertTrue(res['missed'])
        self.assertEqual(2, len(res['events']))

    def test_missed_when_since_from_before_restart(self):
        self._active()
        res = self.monitor.get_events(since=self.monitor._seq + 1000)
        self.assertTrue(res['missed'])

    def test_inactive_waits_for_the_timeout(self):
        # A client looping on long polls must not hammer the server while
        # smcli is down.
        start = time.time()
        res = self.monitor.get_events(since=self.monitor._seq, timeout=1)
        self.assertGreaterEqual(time.time() - start, 0.9)
        self.assertFalse(res['active'])
        self.assertFalse(res['missed'])

    def test_inactive_wakes_up_on_gap(self):
        since = self.monitor._seq
        timer = threading.Timer(0.2, self.monitor._mark_gap,
                                kwargs={'active': True})
        timer.start()
        self.addCleanup(timer.cancel)
        start = time.time()
        res = self.monitor.get_events(since=since, timeout=10)
        self.assertLess(time.time() - start, 5)
        self.assertTrue(res['missed'])
        self.assertTrue(res['active'])

    def test_gap_is_reported_as_missed(self):
        self._active()
        self.monitor._add_event('LOGON', 'A')
        since = self.monitor._seq
        self.monitor._mark_gap()
        res = self.monitor.get_events(since=since)
        self.assertTrue(res['missed'])
        self.assertEqual(self.monitor._seq, res['last_seq'])
        # a consumer that resynchronized is not told again
        res = self.monitor.get_events(since=res['last_seq'])
        self.assertFalse(res['missed'])

    def test_gap_between_events_is_reported_as_missed(self):
        self._active()
        since = self.monitor._seq
        self.monitor._add_event('LOGON', 'A')
        self.monitor._mark_gap()
        self.monitor._add_event('LOGOFF', 'B')
        res = self.monitor.get_events(since=since)
        self.assertTrue(res['missed'])
        self.assertEqual(2, len(res['events']))

    def test_gap_after_the_last_event_is_reported_as_missed(self):
        self._active()
        since = self.monitor._seq
        self.monitor._add_event('LOGON', 'A')
        self.monitor._mark_gap()
        res = self.monitor.get_events(since=since)
        self.assertTrue(res['missed'])
        self.assertFalse(
            self.monitor.get_events(since=res['last_seq'])['missed'])

    def test_status_subscribed_sets_active_and_leaves_gap(self):
        since = self.monitor._seq
        self.monitor._handle_status('SUBSCRIBED')
        res = self.monitor.get_events(since=since)
        self.assertTrue(res['active'])
        self.assertTrue(res['missed'])

    def test_status_unsubscribed_clears_active_and_leaves_gap(self):
        self._active()
        since = self.monitor._seq
        self.monitor._handle_status('UNSUBSCRIBED')
        res = self.monitor.get_events(since=since)
        self.assertFalse(res['active'])
        self.assertTrue(res['missed'])

    def test_status_event_lost_keeps_active_and_leaves_gap(self):
        self._active()
        since = self.monitor._seq
        self.monitor._handle_status('EVENT_LOST')
        res = self.monitor.get_events(since=since)
        self.assertTrue(res['active'])
        self.assertTrue(res['missed'])

    def test_long_poll_wakes_on_event(self):
        self._active()
        since = self.monitor._seq
        timer = threading.Timer(
            0.2, self.monitor._add_event, args=('LOGOFF', 'A'))
        timer.start()
        self.addCleanup(timer.cancel)
        res = self.monitor.get_events(since=since, timeout=10)
        self.assertEqual(1, len(res['events']))
        self.assertEqual('LOGOFF', res['events'][0]['type'])

    def test_long_poll_times_out(self):
        self._active()
        start = time.time()
        res = self.monitor.get_events(since=self.monitor._seq, timeout=1)
        self.assertGreaterEqual(time.time() - start, 0.9)
        self.assertEqual([], res['events'])
        self.assertTrue(res['active'])

    def test_collects_events_from_subprocess(self):
        script = ("echo 'STATUS SUBSCRIBED'; "
                  "echo 'EVENT LOGON    userid=LINUX001 type=0'; "
                  "echo 'INFO: noise'; "
                  "echo 'EVENT LOGOFF   userid=LINUX001 type=1'; sleep 5")
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', script], restart_delay=3600)
        self.addCleanup(monitor.stop)
        monitor.start()
        self.assertTrue(_wait_for(lambda: len(monitor._events) == 2))
        # the events follow each other, a consumer which has seen the event
        # before the first one gets both without a gap
        since = monitor._events[0]['seq'] - 1
        res = monitor.get_events(since=since)
        self.assertEqual(['LOGON', 'LOGOFF'],
                         [e['type'] for e in res['events']])
        self.assertFalse(res['missed'])
        self.assertTrue(res['active'])

    def test_not_active_until_smcli_is_subscribed(self):
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', 'sleep 5'], restart_delay=3600)
        self.addCleanup(monitor.stop)
        monitor.start()
        self.assertTrue(_wait_for(lambda: monitor._proc is not None))
        time.sleep(0.3)
        self.assertFalse(monitor.get_events()['active'])

    def test_unsubscribed_status_makes_api_inactive(self):
        script = ("echo 'STATUS SUBSCRIBED'; sleep 0.5; "
                  "echo 'STATUS UNSUBSCRIBED'; sleep 5")
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', script], restart_delay=3600)
        self.addCleanup(monitor.stop)
        monitor.start()
        self.assertTrue(_wait_for(lambda: monitor._active))
        self.assertTrue(_wait_for(lambda: not monitor._active))

    def test_restart_of_smcli_is_reported_as_missed(self):
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', "echo 'STATUS SUBSCRIBED'; sleep 1"],
            restart_delay=0.3)
        self.addCleanup(monitor.stop)
        monitor.start()
        self.assertTrue(_wait_for(lambda: monitor._active))
        since = monitor._seq
        # smcli exits, the monitor restarts it and the consumer, which holds
        # the last sequence, must not see a seamless stream
        self.assertTrue(_wait_for(lambda: monitor._seq > since + 1))
        self.assertTrue(monitor.get_events(since=since)['missed'])

    def test_stderr_of_smcli_is_logged(self):
        script = "echo 'ERROR: queue gone' >&2; sleep 5"
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', script], restart_delay=3600)
        self.addCleanup(monitor.stop)
        with mock.patch.object(hostevents, 'LOG') as log:
            monitor.start()
            self.assertTrue(_wait_for(lambda: any(
                'queue gone' in str(c) for c in log.warning.call_args_list)))

    def test_stop_before_smcli_started_does_not_start_it(self):
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', 'sleep 30'], restart_delay=3600)
        monitor.stop()
        with mock.patch.object(hostevents.subprocess, 'Popen') as popen:
            monitor._consume_smcli()
        popen.assert_not_called()

    def test_signal_group_error_is_logged(self):
        proc = mock.Mock(pid=4242)
        with mock.patch.object(hostevents.os, 'killpg',
                               side_effect=OSError(1, 'denied')):
            with mock.patch.object(hostevents, 'LOG') as log:
                self.assertFalse(hostevents.HostEventMonitor._signal_group(
                    proc, 15))
        log.error.assert_called_once()

    def test_signal_group_missing_process_is_not_an_error(self):
        proc = mock.Mock(pid=4242)
        with mock.patch.object(hostevents.os, 'killpg',
                               side_effect=OSError(3, 'no process')):
            with mock.patch.object(hostevents, 'LOG') as log:
                self.assertFalse(hostevents.HostEventMonitor._signal_group(
                    proc, 15))
        log.error.assert_not_called()

    def _start_and_get_proc(self, script):
        monitor = hostevents.HostEventMonitor(
            cmd=['sh', '-c', script], restart_delay=3600)
        monitor.start()
        deadline = time.time() + 5
        while monitor._proc is None and time.time() < deadline:
            time.sleep(0.05)
        self.assertIsNotNone(monitor._proc)
        return monitor, monitor._proc

    def _wait_exit(self, proc):
        # the monitor thread is in proc.wait(), so poll() can lag a moment
        deadline = time.time() + 5
        while proc.poll() is None and time.time() < deadline:
            time.sleep(0.05)
        return proc.poll()

    def test_stop_terminates_subprocess(self):
        monitor, proc = self._start_and_get_proc('sleep 30')
        monitor.stop()
        self.assertIsNotNone(self._wait_exit(proc))

    def test_stop_kills_subprocess_ignoring_sigterm(self):
        monitor, proc = self._start_and_get_proc(
            'trap "" TERM; while :; do sleep 1; done')
        time.sleep(0.3)
        with mock.patch.object(hostevents, 'STOP_WAIT_SECONDS', 0.5):
            monitor.stop()
        self.assertIsNotNone(self._wait_exit(proc))

    def test_stop_monitor_without_monitor(self):
        with mock.patch.object(hostevents, '_MONITOR', None):
            hostevents.stop_monitor()

    def test_stop_monitor_stops_started_monitor(self):
        fake = mock.Mock()
        with mock.patch.object(hostevents, '_MONITOR', fake):
            hostevents.stop_monitor()
        fake.stop.assert_called_once_with()
