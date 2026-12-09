#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0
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

import json
import mock
import unittest

from zvmsdk import returncode
from zvmsdk import sdkserver


class SDKServerServeAPITestCase(unittest.TestCase):

    def setUp(self):
        # Do not run __init__(), which creates a real SDKAPI
        self.server = sdkserver.SDKServer.__new__(sdkserver.SDKServer)
        self.server.sdkapi = mock.Mock(spec=['guest_get_power_state'])
        self.client = mock.Mock()
        self.client.send.side_effect = lambda data: len(data)
        self.addr = ('127.0.0.1', 12345)

    def _serve(self, request):
        self.client.recv.return_value = request
        self.server.serve_API(self.client, self.addr)
        self.client.close.assert_called_once_with()
        self.client.send.assert_called_once()
        return json.loads(self.client.send.call_args[0][0].decode())

    def test_serve_API_wrong_input(self):
        results = self._serve(b'"not a list"')
        self.assertEqual(500, results['overallRC'])
        self.assertIn('wrong input', results['errmsg'])

    def test_serve_API_wrong_api_name(self):
        results = self._serve(b'["no_such_api", [], {}]')
        self.assertEqual(400, results['overallRC'])
        self.assertIn('wrong API name', results['errmsg'])

    def test_serve_API_success(self):
        self.server.sdkapi.guest_get_power_state.return_value = 'on'
        results = self._serve(b'["guest_get_power_state", ["TEST"], {}]')
        self.assertEqual(0, results['overallRC'])
        self.assertEqual('on', results['output'])

    def test_serve_API_no_data(self):
        self.client.recv.return_value = b''
        self.server.serve_API(self.client, self.addr)
        self.client.send.assert_not_called()
        self.client.close.assert_called_once_with()

    def test_construct_errors_keep_templates(self):
        internal = dict(returncode.errors['internal'][0])
        api_error = dict(returncode.errors['API'][0])
        self.server.construct_internal_error('msg')
        self.server.construct_api_name_error('msg')
        self.assertEqual(internal, returncode.errors['internal'][0])
        self.assertEqual(api_error, returncode.errors['API'][0])
