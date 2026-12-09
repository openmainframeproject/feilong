#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2022 IBM Corp.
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

from mock import Mock, call, patch
from smtLayer import changeVM, ReqHandle
from smtLayer.tests.unit import base


class SMTChangeVMTestCase(base.SMTTestCase):
    """Test cases for changeVM.py in smtLayer."""

    @staticmethod
    def mock_reset(*args):
        """Reset mock objects in args"""
        for m in args:
            if isinstance(m, Mock):
                m.reset_mock()

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    def test_undedicate(self, mock_logon, mock_smcli, mock_print):
        """Test undedicate()"""
        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.parms['vaddr'] = 'fake_vaddr'
        parms = [
            "-T", rh.userid,
            "-v", rh.parms['vaddr']]

        # case1:
        # Image_Device_Undedicate_DM:
        #   overallRC != 0 and not (rc == 404 and rs == 8)
        mock_smcli.return_value = {
            'overallRC': 8,
            'rc': 400,
            'rs': 9,
            'errno': 0,
            'strError': '',
            'response': ['fake_resp'],
            'logEntries': []
        }
        results = changeVM.undedicate(rh)
        # verify
        mock_smcli.assert_called_once_with(
            rh, "Image_Device_Undedicate_DM", parms, hideInLog=[])
        mock_print.assert_called_once_with(
            "ES", ['fake_resp'])
        mock_logon.assert_not_called()
        self.assertEqual(results, 8)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

        # case2: VM not logged on
        # Image_Device_Undedicate_DM:
        #   overallRC != 0 and (rc == 404 and rs == 8)
        mock_smcli.return_value = {
            'overallRC': 8,
            'rc': 404,
            'rs': 8,
            'errno': 0,
            'strError': '',
            'response': ['fake_resp'],
            'logEntries': []
        }
        mock_logon.return_value = {
            'overallRC': 0,
            'rc': 0,
            'rs': 1
        }
        results = changeVM.undedicate(rh)
        # verify
        mock_smcli.assert_called_once_with(
            rh, "Image_Device_Undedicate_DM", parms, hideInLog=[])
        mock_logon.assert_called_once_with(rh, rh.userid)
        mock_print.assert_called_once_with(
            "ES", ['fake_resp'])
        self.assertEqual(results, 8)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

        # case3: VM logged on
        # Image_Device_Undedicate_DM:
        #   overallRC != 0 and (rc == 404 and rs == 8)
        # Image_Device_Undedicate:
        #   overallRC != 0
        mock_smcli.side_effect = [
            {'overallRC': 8,
             'rc': 404,
             'rs': 8,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp'],
             'logEntries': []},
            {'overallRC': 8,
             'rc': 204,
             'rs': 8,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp2'],
             'logEntries': []}]
        mock_logon.return_value = {
            'overallRC': 0,
            'rc': 0,
            'rs': 0
        }
        results = changeVM.undedicate(rh)
        # verify
        expected_calls = [call(rh, "Image_Device_Undedicate_DM", parms, hideInLog=[]),
                          call(rh, "Image_Device_Undedicate", parms)]
        self.assertEqual(mock_smcli.mock_calls, expected_calls)
        mock_logon.assert_called_once_with(rh, rh.userid)
        mock_print.assert_called_once_with(
            "ES", ['fake_resp2'])
        self.assertEqual(results, 8)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

        # case4: VM logged on
        # Image_Device_Undedicate_DM:
        #   overallRC != 0 and (rc == 404 and rs == 8)
        # Image_Device_Undedicate:
        #   overallRC == 0
        mock_smcli.side_effect = [
            {'overallRC': 8,
             'rc': 404,
             'rs': 8,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp'],
             'logEntries': []},
            {'overallRC': 0,
             'rc': 0,
             'rs': 0,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp2'],
             'logEntries': []}]
        mock_logon.return_value = {
            'overallRC': 0,
            'rc': 0,
            'rs': 0
        }
        results = changeVM.undedicate(rh)
        # verify
        expected_calls = [call(rh, "Image_Device_Undedicate_DM", parms, hideInLog=[]),
                          call(rh, "Image_Device_Undedicate", parms)]
        self.assertEqual(mock_smcli.mock_calls, expected_calls)
        mock_logon.assert_called_once_with(rh, rh.userid)
        mock_print.assert_called_once_with(
            "N", "UnDedicated device fake_vaddr from the active configuration.")
        self.assertEqual(results, 0)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

        # case5: VM logged on
        # Image_Device_Undedicate_DM:
        #   overallRC == 0
        # Image_Device_Undedicate:
        #   overallRC == 0
        mock_smcli.side_effect = [
            {'overallRC': 0,
             'rc': 0,
             'rs': 0,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp'],
             'logEntries': []},
            {'overallRC': 0,
             'rc': 0,
             'rs': 0,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp2'],
             'logEntries': []}]
        mock_logon.return_value = {
            'overallRC': 0,
            'rc': 0,
            'rs': 0
        }
        results = changeVM.undedicate(rh)
        # verify
        expected_calls = [call(rh, "Image_Device_Undedicate_DM", parms, hideInLog=[]),
                          call(rh, "Image_Device_Undedicate", parms)]
        self.assertEqual(mock_smcli.mock_calls, expected_calls)
        mock_logon.assert_called_once_with(rh, rh.userid)
        mock_print.assert_called_once_with(
            "N", "UnDedicated device fake_vaddr from the active configuration.")
        self.assertEqual(results, 0)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

        # case6: VM logged on
        # Image_Device_Undedicate_DM:
        #   overallRC == 0
        # Image_Device_Undedicate:
        #   overallRC != 0
        mock_smcli.side_effect = [
            {'overallRC': 0,
             'rc': 0,
             'rs': 0,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp'],
             'logEntries': []},
            {'overallRC': 8,
             'rc': 204,
             'rs': 8,
             'errno': 0,
             'strError': '',
             'response': ['fake_resp2'],
             'logEntries': []}]
        mock_logon.return_value = {
            'overallRC': 0,
            'rc': 0,
            'rs': 0
        }
        results = changeVM.undedicate(rh)
        # verify
        expected_calls = [call(rh, "Image_Device_Undedicate_DM", parms, hideInLog=[]),
                          call(rh, "Image_Device_Undedicate", parms)]
        self.assertEqual(mock_smcli.mock_calls, expected_calls)
        mock_logon.assert_called_once_with(rh, rh.userid)
        mock_print.assert_called_once_with(
            "ES", ['fake_resp2'])
        self.assertEqual(results, 8)
        # cleanup
        self.mock_reset(mock_smcli, mock_logon, mock_print)
        rh.updateResults({}, reset=2)

    def _add_disk_rh(self):
        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'FAKEUSER'
        rh.parms['vaddr'] = '0100'
        rh.parms['diskPool'] = 'POOL1'
        rh.parms['diskSize'] = '100'
        # the active configuration is only updated after installFS
        rh.parms['fileSystem'] = 'ext4'
        rh.parms['mode'] = 'MR'
        return rh

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'VMCPHandler')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    @patch.object(changeVM, 'installFS')
    @patch.object(changeVM.generalUtils, 'cvtToCyl')
    @patch.object(changeVM, 'config')
    def _test_add_disk_active(self, func, disk_type, use_smapi,
                              mock_conf, mock_cvt, mock_fs, mock_logon,
                              mock_smcli, mock_vmcp_cls, mock_print):
        mock_conf.CONF.zvm.use_smapi = use_smapi
        mock_cvt.return_value = ({'overallRC': 0}, 100)
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_fs.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        ok = {'overallRC': 0, 'rc': 0, 'rs': 0, 'errno': 0,
              'strError': '', 'response': []}
        mock_smcli.return_value = ok
        mock_vmcp_cls.return_value.add_disk.return_value = ok
        rh = self._add_disk_rh()

        self.assertEqual(0, func(rh))
        return rh, mock_smcli, mock_vmcp_cls

    def test_add3390_active_vmcp_path(self):
        rh, smcli, vmcp = self._test_add_disk_active(
            changeVM.add3390, '3390', False)
        vmcp.assert_called_once_with(rh)
        vmcp.return_value.add_disk.assert_called_once_with('0100', 'MR')
        # only the directory entry call uses SMAPI
        self.assertEqual(1, smcli.call_count)
        self.assertEqual('Image_Disk_Create_DM', smcli.call_args[0][1])

    def test_add3390_active_smapi_path(self):
        rh, smcli, vmcp = self._test_add_disk_active(
            changeVM.add3390, '3390', True)
        vmcp.assert_not_called()
        self.assertEqual(2, smcli.call_count)
        self.assertEqual('Image_Disk_Create', smcli.call_args[0][1])
        self.assertEqual(["-T", "FAKEUSER", "-v", "0100", "-m", "MR"],
                         smcli.call_args[0][2])

    def test_add9336_active_vmcp_path(self):
        rh, smcli, vmcp = self._test_add_disk_active(
            changeVM.add9336, '9336', False)
        vmcp.assert_called_once_with(rh)
        vmcp.return_value.add_disk.assert_called_once_with('0100', 'MR')
        self.assertEqual(1, smcli.call_count)

    def test_add9336_active_smapi_path(self):
        rh, smcli, vmcp = self._test_add_disk_active(
            changeVM.add9336, '9336', True)
        vmcp.assert_not_called()
        self.assertEqual(2, smcli.call_count)
        self.assertEqual(["-T", "FAKEUSER", "-v", "0100", "-m", "MR"],
                         smcli.call_args[0][2])

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'VMCPHandler')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    @patch.object(changeVM, 'config')
    def test_dedicate_active_vmcp_path(self, mock_conf, mock_logon,
                                       mock_smcli, mock_vmcp_cls, mock_print):
        mock_conf.CONF.zvm.use_smapi = False
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_smcli.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0, 'response': []}
        mock_vmcp_cls.return_value.attach_device.return_value = {'overallRC': 0, 'response': ''}

        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'TESTUSER'
        rh.parms = {'vaddr': '1A00', 'raddr': '2B00', 'mode': '0'}

        self.assertEqual(0, changeVM.dedicate(rh))
        mock_vmcp_cls.return_value.attach_device.assert_called_once_with()
        self.assertEqual(1, mock_smcli.call_count)
        self.assertEqual('Image_Device_Dedicate_DM', mock_smcli.call_args[0][1])

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'VMCPHandler')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    @patch.object(changeVM, 'config')
    def test_dedicate_active_vmcp_path_fails(self, mock_conf, mock_logon,
                                             mock_smcli, mock_vmcp_cls, mock_print):
        mock_conf.CONF.zvm.use_smapi = False
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_smcli.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0, 'response': []}
        mock_vmcp_cls.return_value.attach_device.return_value = {
            'overallRC': 1, 'rc': 1, 'rs': 0, 'response': 'HCP error'}

        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'TESTUSER'
        rh.parms = {'vaddr': '1A00', 'raddr': '2B00', 'mode': '0'}

        self.assertEqual(1, changeVM.dedicate(rh))
        self.assertEqual(1, rh.results['overallRC'])

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'VMCPHandler')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    @patch.object(changeVM, 'config')
    def test_undedicate_active_vmcp_path(self, mock_conf, mock_logon,
                                         mock_smcli, mock_vmcp_cls, mock_print):
        mock_conf.CONF.zvm.use_smapi = False
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_smcli.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0, 'response': []}
        mock_vmcp_cls.return_value.detach_device.return_value = {'overallRC': 0, 'response': ''}

        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'TESTUSER'
        rh.parms = {'vaddr': '1A00'}

        self.assertEqual(0, changeVM.undedicate(rh))
        mock_vmcp_cls.return_value.detach_device.assert_called_once_with()
        self.assertEqual(1, mock_smcli.call_count)
        self.assertEqual('Image_Device_Undedicate_DM', mock_smcli.call_args[0][1])

    @patch.object(ReqHandle.ReqHandle, 'printLn')
    @patch.object(changeVM, 'VMCPHandler')
    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'isLoggedOn')
    @patch.object(changeVM, 'config')
    def test_undedicate_active_vmcp_path_fails(self, mock_conf, mock_logon,
                                               mock_smcli, mock_vmcp_cls, mock_print):
        mock_conf.CONF.zvm.use_smapi = False
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_smcli.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0, 'response': []}
        mock_vmcp_cls.return_value.detach_device.return_value = {
            'overallRC': 1, 'rc': 1, 'rs': 0, 'response': 'HCP error'}

        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'TESTUSER'
        rh.parms = {'vaddr': '1A00'}

        self.assertEqual(1, changeVM.undedicate(rh))
        self.assertEqual(1, rh.results['overallRC'])

    @patch.object(changeVM, 'invokeSMCLI')
    @patch.object(changeVM, 'execCmdThruIUCV')
    @patch.object(changeVM, 'disableEnableDisk')
    @patch.object(changeVM, 'isLoggedOn')
    def test_removeDisk_active_disk_not_attached(self, mock_logon,
                                                 mock_disable, mock_iucv,
                                                 mock_smcli):
        """removeDisk() ignores HCP040E from the detach on an active guest"""
        rh = ReqHandle.ReqHandle(captureLogs=False, smt=Mock())
        rh.userid = 'TESTUSER'
        rh.parms['vaddr'] = '0101'
        mock_logon.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0}
        mock_disable.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0,
                                     'response': ''}
        # Response as built by execCmdThruIUCV() with message 0316
        mock_iucv.return_value = {
            'overallRC': 2, 'rc': 8, 'rs': 1, 'errno': 0,
            'response': 'ULTSMP0316E On TESTUSER, command sent through IUCV '
                        'failed. cmd: /sbin/vmcp detach 0101, rc: 8, rs: 1, '
                        'out: ERROR: HCPDTV040E Device 0101 does not exist'}
        mock_smcli.return_value = {'overallRC': 0, 'rc': 0, 'rs': 0,
                                   'response': ''}

        changeVM.removeDisk(rh)

        mock_iucv.assert_called_once_with(rh, 'TESTUSER',
                                          '/sbin/vmcp detach 0101')
        mock_smcli.assert_called_once_with(
            rh, "Image_Disk_Delete_DM",
            ["-T", 'TESTUSER', "-v", '0101', "-e", "0"])
        self.assertEqual(0, rh.results['overallRC'])
