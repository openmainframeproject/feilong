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

"""z/VM guest logon/logoff events for the ``/host/events`` API.

The sdkserver owns a single ``smcli Event_Subscribe`` subprocess and keeps the
events it prints in a bounded in-memory buffer. API consumers read the buffer
with ``HostEventMonitor.get_events``, which supports long polling, so they do
not have to poll z/VM for power state changes.

Only one consumer of ``smcli Event_Subscribe`` is supported per Feilong VM:
the sdkserver. This is a convention, it is not enforced by a lock.

Events can be lost without the consumers seeing it in the event stream: when
smcli is restarted, when the SMAPI subscription is lost and established again
and when smcli can not queue an event. In all these cases the monitor leaves a
hole in the event sequence (see ``_mark_gap``), so every API consumer gets
``missed: True`` and resynchronizes.

NOTE: the ``smcli Event_Subscribe`` command line and its output format are an
internal interface of this module. They are not stable and are not part of
the Feilong contract; the contract is the ``host_get_events`` API only.
"""

import collections
import errno
import os
import re
import signal
import subprocess
import threading
import time

from zvmsdk import log


LOG = log.LOG

SMCLI_EVENT_CMD = ['sudo', '/opt/zthin/bin/smcli', 'Event_Subscribe']

# Events kept for slow consumers. A consumer that falls further behind than
# this gets 'missed': True and must resynchronize.
EVENT_BUFFER_SIZE = 4096
# Upper limit of a single long poll. It stays below common HTTP gateway
# timeouts so the request is not cut off by a proxy or the web server.
MAX_WAIT_SECONDS = 30
# Delay before smcli is started again after it exited.
RESTART_DELAY_SECONDS = 30
# How long stop() waits for smcli to exit before it is killed.
STOP_WAIT_SECONDS = 5

# The only line formats accepted from smcli, for example:
#   EVENT LOGON    userid=LINUX001 type=0
#   STATUS SUBSCRIBED
_EVENT_RE = re.compile(
    r'^EVENT\s+(LOGON|LOGOFF)\s+userid=([A-Za-z0-9$#@_-]{1,8})\s+type=[01]$')
_STATUS_RE = re.compile(r'^STATUS\s+(SUBSCRIBED|UNSUBSCRIBED|EVENT_LOST)$')

_MONITOR = None
_MONITOR_LOCK = threading.Lock()


def get_monitor():
    global _MONITOR
    with _MONITOR_LOCK:
        if _MONITOR is None:
            _MONITOR = HostEventMonitor()
        return _MONITOR


def stop_monitor():
    """Stop the monitor and its smcli subprocess, if they were started."""
    with _MONITOR_LOCK:
        monitor = _MONITOR
    if monitor is not None:
        monitor.stop()


def parse_event_line(line):
    """Parse one smcli output line.

    :returns: (event_type, userid) or None when the line is not an event.
    """
    match = _EVENT_RE.match(line.strip())
    if not match:
        return None
    return match.group(1), match.group(2).upper()


def parse_status_line(line):
    """Parse one smcli output line.

    :returns: 'SUBSCRIBED', 'UNSUBSCRIBED' or 'EVENT_LOST', or None when the
        line is not a status line.
    """
    match = _STATUS_RE.match(line.strip())
    if not match:
        return None
    return match.group(1)


class HostEventMonitor(object):

    def __init__(self, cmd=None, buffer_size=EVENT_BUFFER_SIZE,
                 restart_delay=RESTART_DELAY_SECONDS):
        self._cmd = list(cmd or SMCLI_EVENT_CMD)
        self._restart_delay = restart_delay
        self._events = collections.deque(maxlen=buffer_size)
        # The sequence starts at the start time in ms, so a consumer holding
        # a sequence from before an sdkserver restart sees 'missed' and
        # resynchronizes.
        self._seq = int(time.time() * 1000)
        self._cond = threading.Condition()
        # True while smcli reports an established SMAPI subscription
        self._active = False
        self._stopped = threading.Event()
        self._thread = None
        # _proc_lock makes Popen + self._proc = proc atomic against stop()
        self._proc_lock = threading.Lock()
        self._proc = None

    def start(self):
        with self._cond:
            if self._thread is not None:
                return
            self._thread = threading.Thread(target=self._run,
                                            name='host-event-monitor')
            self._thread.daemon = True
            self._thread.start()

    def stop(self):
        """Stop collecting and make sure the smcli subprocess is gone.

        The sdkserver calls this (stop_monitor) when it stops, from its
        signal handler and from the end of start_daemon. Otherwise smcli is
        left running after a restart: sudo moves it out
        of the service cgroup, so systemd does not clean it up, and it takes
        events away from the next subscriber.

        smcli is started in its own session and the signal goes to the whole
        process group. A signal sent only to the sudo process is not relayed
        to smcli when it comes from the same process group as sudo.
        """
        self._stopped.set()
        with self._proc_lock:
            proc = self._proc
        if proc is None:
            return
        if not self._signal_group(proc, signal.SIGTERM):
            return
        deadline = time.time() + STOP_WAIT_SECONDS
        while proc.poll() is None and time.time() < deadline:
            time.sleep(0.1)
        if proc.poll() is None:
            self._signal_group(proc, signal.SIGKILL)

    @staticmethod
    def _signal_group(proc, sig):
        try:
            os.killpg(proc.pid, sig)
        except OSError as err:
            if err.errno != errno.ESRCH:
                # EPERM: smcli runs as root through sudo and the sdkserver
                # is not allowed to signal it.
                LOG.error("Unable to send signal %s to the smcli "
                          "Event_Subscribe process group %s: %s",
                          sig, proc.pid, err)
            return False
        return True

    def _mark_gap(self, active=None):
        """Leave a hole in the event sequence.

        Events may have been lost. The sequence is moved on without storing an
        event, so a consumer that holds the last sequence sees that the next
        sequence is not ``since + 1`` and gets ``missed: True``. Long polls
        are woken up so the consumers learn it at once.

        :param active: new value of the active flag, None to keep it.
        """
        with self._cond:
            if active is not None:
                self._active = active
            self._seq += 1
            self._cond.notify_all()

    def _add_event(self, event_type, userid):
        with self._cond:
            self._seq += 1
            self._events.append({'seq': self._seq, 'type': event_type,
                                 'userid': userid,
                                 'time': int(time.time())})
            self._cond.notify_all()

    def _handle_status(self, status):
        LOG.info("smcli Event_Subscribe status: %s", status)
        if status == 'SUBSCRIBED':
            # Events from the time without subscription are lost
            self._mark_gap(active=True)
        elif status == 'UNSUBSCRIBED':
            self._mark_gap(active=False)
        else:
            self._mark_gap()

    def _run(self):
        while not self._stopped.is_set():
            try:
                self._consume_smcli()
            except Exception as err:
                LOG.error("Host event monitor failed: %s", err)
            self._mark_gap(active=False)
            if self._stopped.wait(self._restart_delay):
                break
            LOG.warning("Restarting smcli Event_Subscribe")

    @staticmethod
    def _log_stderr(proc):
        try:
            for line in proc.stderr:
                line = line.strip()
                if line:
                    LOG.warning("smcli Event_Subscribe: %s", line[:500])
        except (OSError, ValueError):
            pass

    def _consume_smcli(self):
        with self._proc_lock:
            if self._stopped.is_set():
                return
            proc = subprocess.Popen(self._cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE,
                                    close_fds=True, universal_newlines=True,
                                    start_new_session=True)
            self._proc = proc
        LOG.info("Started smcli Event_Subscribe, pid %s", proc.pid)
        # The new smcli has not subscribed yet: events were lost in between
        # and the API is not active until smcli reports SUBSCRIBED.
        self._mark_gap(active=False)
        err_thread = threading.Thread(target=self._log_stderr, args=(proc,),
                                      name='host-event-monitor-stderr')
        err_thread.daemon = True
        err_thread.start()
        try:
            for line in proc.stdout:
                parsed = parse_event_line(line)
                if parsed is not None:
                    self._add_event(*parsed)
                    continue
                status = parse_status_line(line)
                if status is not None:
                    self._handle_status(status)
                    continue
                LOG.debug("Ignored unexpected Event_Subscribe output")
        finally:
            self._proc = None
            proc.stdout.close()
            rc = proc.wait()
            err_thread.join(STOP_WAIT_SECONDS)
            proc.stderr.close()
            LOG.warning("smcli Event_Subscribe exited with rc %s", rc)

    def get_events(self, since=None, timeout=0):
        """Return the events newer than ``since``, waiting up to ``timeout``.

        :param since: sequence of the last event the caller has seen. When
            None, no events are returned and the result only tells the
            current ``last_seq`` to start from.
        :param timeout: seconds to wait for a new event when there is none.
            The wait also ends when events were lost. It is not cut short
            when ``active`` is False, so a client looping on long polls does
            not hammer the server while smcli is restarted.
        :returns: dict with 'last_seq', 'active' (smcli has an established
            SMAPI subscription), 'missed' (events were lost, the caller must
            resynchronize) and 'events' (list of dicts with seq, type, userid
            and time).
        """
        self.start()
        timeout = min(max(timeout, 0), MAX_WAIT_SECONDS)
        deadline = time.time() + timeout
        with self._cond:
            while True:
                newer = []
                missed = False
                if since is not None:
                    newer = [e for e in self._events if e['seq'] > since]
                    # Every sequence after 'since' must be a stored event.
                    # A hole (events dropped by the buffer, or a gap left by
                    # _mark_gap anywhere, even at the end) means events may
                    # have been lost.
                    missed = since > self._seq or (
                        len(newer) != self._seq - since)
                remaining = deadline - time.time()
                if since is None or newer or missed or remaining <= 0:
                    return {'last_seq': self._seq, 'active': self._active,
                            'missed': missed, 'events': newer}
                self._cond.wait(remaining)
