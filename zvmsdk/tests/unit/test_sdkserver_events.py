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

import jsonschema
import mock
import signal
import unittest

from zvmsdk import hostevents
from zvmsdk import sdkserver
from zvmsdk.sdkwsgi.schemas import host as host_schemas


class SdkServerHostEventsTestCase(unittest.TestCase):

    @mock.patch.object(hostevents, 'stop_monitor')
    def test_stop_signal_stops_monitor_and_exits(self, mock_stop):
        with self.assertRaises(SystemExit) as ctx:
            sdkserver._handle_stop_signal(signal.SIGTERM, None)
        self.assertEqual(0, ctx.exception.code)
        mock_stop.assert_called_once_with()

    @mock.patch.object(hostevents, 'stop_monitor')
    @mock.patch.object(hostevents, 'get_monitor')
    @mock.patch.object(sdkserver, 'SDKServer')
    @mock.patch.object(signal, 'signal')
    def test_start_daemon_starts_monitor_and_handles_signals(
            self, mock_signal, mock_server, mock_get_monitor, mock_stop):
        order = mock.Mock()
        order.attach_mock(mock_server.return_value.setup, 'setup')
        order.attach_mock(mock_get_monitor.return_value.start, 'monitor')
        order.attach_mock(mock_server.return_value.run, 'run')

        sdkserver.start_daemon()

        mock_signal.assert_any_call(signal.SIGTERM,
                                    sdkserver._handle_stop_signal)
        mock_signal.assert_any_call(signal.SIGINT,
                                    sdkserver._handle_stop_signal)
        # the monitor runs before the server accepts the first request
        self.assertEqual(['setup', 'monitor', 'run'],
                         [c[0] for c in order.mock_calls])
        mock_stop.assert_called_once_with()


class HostEventsSchemaTestCase(unittest.TestCase):

    def _validate(self, params):
        jsonschema.validate(params, host_schemas.events)

    def test_valid_values(self):
        self._validate({'since': ['0'], 'timeout': ['30']})
        self._validate({})

    def test_empty_values_are_rejected(self):
        for name in ('since', 'timeout'):
            with self.assertRaises(jsonschema.ValidationError):
                self._validate({name: ['']})

    def test_invalid_values_are_rejected(self):
        for value in ('-1', 'abc', '1.5', ' 1', '1' * 19):
            with self.assertRaises(jsonschema.ValidationError):
                self._validate({'since': [value]})
