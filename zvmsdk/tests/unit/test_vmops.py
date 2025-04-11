#  SPDX-License-Identifier: Apache-2.0
#  Copyright 2025 Contributors to the Feilong Project.
#  Copyright 2017,2025 IBM Corp.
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
import tempfile

from zvmsdk import dist
from zvmsdk import exception
from zvmsdk import vmops
from zvmsdk.tests.unit import base


class SDKVMOpsTestCase(base.SDKTestCase):
    def setUp(self):
        super(SDKVMOpsTestCase, self).setUp()
        self.vmops = vmops.get_vmops()

    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    def test_get_power_state(self, gps):
        gps.return_value = 'on'
        self.vmops.get_power_state('cbi00063')
        gps.assert_called_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.get_guest_connection_status")
    def test_is_reachable(self, ggcs):
        ggcs.return_value = True
        ret = self.vmops.is_reachable('cbi00063')
        self.assertEqual(ret, True)

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_start")
    def test_guest_start(self, guest_start):
        self.vmops.guest_start('cbi00063')
        guest_start.assert_called_once_with('cbi00063')

    @mock.patch('zvmsdk.vmops.VMOps.is_reachable')
    @mock.patch('zvmsdk.vmops.VMOps.wait_for_reachable')
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_start")
    def test_guest_start_timeout(self, guest_start, wait, is_up):
        is_up.return_value = False
        timeout = 10
        self.assertRaises(exception.SDKGuestOperationError,
                          self.vmops.guest_start, 'cbi00063', timeout)
        guest_start.assert_called_once_with('cbi00063')
        wait.assert_called_once_with('cbi00063', timeout)
        is_up.assert_called_once_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_pause")
    def test_guest_pause(self, guest_pause):
        self.vmops.guest_pause('cbi00063')
        guest_pause.assert_called_once_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_unpause")
    def test_guest_unpause(self, guest_unpause):
        self.vmops.guest_unpause('cbi00063')
        guest_unpause.assert_called_once_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.create_vm")
    def test_create_vm(self, create_vm, namelistadd):
        userid = 'fakeuser'
        cpu = 2
        memory = '2g'
        disk_list = []
        user_profile = 'testprof'
        max_cpu = 10
        max_mem = '4G'
        vdevs = ['1234']
        loaddev = {'portname': '5678', 'lun': '0000000000000000'}
        account = "dummy dummy"
        comment_list = ['comment1', 'comment2 is here']
        self.vmops.create_vm(userid, cpu, memory, disk_list, user_profile,
                             max_cpu, max_mem, '', '', '', vdevs, loaddev,
                             account, comment_list, '', '', '', '')
        create_vm.assert_called_once_with(userid, cpu, memory, disk_list,
                                          user_profile, max_cpu, max_mem,
                                          '', '', '', vdevs, loaddev, account,
                                          comment_list, '', '', '', '', logon_by='')
        namelistadd.assert_called_once_with('TSTNLIST', userid)

    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.create_vm")
    def test_create_vm_with_logon_by(self, create_vm, namelistadd):
        userid = 'fakeuser'
        cpu = 2
        memory = '2g'
        disk_list = []
        user_profile = 'testprof'
        max_cpu = 10
        max_mem = '4G'
        vdevs = ['1234']
        loaddev = {'portname': '5678', 'lun': '0000000000000000'}
        account = "dummy dummy"
        comment_list = ['comment1', 'comment2 is here']
        logon_by = 'BYUSER12'
        self.vmops.create_vm(userid, cpu, memory, disk_list, user_profile,
                             max_cpu, max_mem, '', '', '', vdevs, loaddev,
                             account, comment_list, '', '', '', '',
                             logon_by=logon_by)
        create_vm.assert_called_once_with(userid, cpu, memory, disk_list,
                                          user_profile, max_cpu, max_mem,
                                          '', '', '', vdevs, loaddev, account,
                                          comment_list, '', '', '', '',
                                          logon_by=logon_by)
        namelistadd.assert_called_once_with('TSTNLIST', userid)

    @mock.patch("zvmsdk.smtclient.SMTClient.process_additional_minidisks")
    def test_guest_config_minidisks(self, process_additional_minidisks):
        userid = 'userid'
        disk_list = [{'vdev': '0101',
                      'format': 'ext3',
                      'mntdir': '/mnt/0101'}]
        self.vmops.guest_config_minidisks(userid, disk_list)
        process_additional_minidisks.assert_called_once_with(userid, disk_list)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    def test_is_powered_off(self, check_stat):
        check_stat.return_value = 'off'
        ret = self.vmops.is_powered_off('cbi00063')
        self.assertEqual(True, ret)

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_image_performance_info")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_get_info(self, gps, gipi, gaca, ggov, ggki, ggbu):
        gps.return_value = 'on'
        gipi.return_value = {'used_memory': u'4872872 KB',
                             'used_cpu_time': u'6911844399 uS',
                             'guest_cpus': u'2',
                             'userid': u'CMABVT',
                             'max_memory': u'8388608 KB'}
        gaca.return_value = [0, 1, 2]
        ggov.return_value = 'RHEL8.4'
        kernel_info = 'Linux 4.18.0-305.el8.s390x s390x'
        ggki.return_value = kernel_info
        ggbu.return_value = 'rhel8'
        vm_info = self.vmops.get_info('fakeid')
        gps.assert_called_once_with('fakeid')
        gipi.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        ggov.assert_called_once_with('fakeid')
        ggki.assert_called_once_with('fakeid')
        self.assertEqual(vm_info['power_state'], 'on')
        self.assertEqual(vm_info['max_mem_kb'], 8388608)
        self.assertEqual(vm_info['mem_kb'], 4872872)
        self.assertEqual(vm_info['num_cpu'], 2)
        self.assertEqual(vm_info['cpu_time_us'], 6911844399)
        self.assertEqual(vm_info['online_cpu_num'], 3)
        self.assertEqual(vm_info['os_distro'], 'RHEL8.4')
        self.assertEqual(vm_info['kernel_info'], kernel_info)

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_image_performance_info")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_get_info_rhcos_vm(self, gps, gipi, ggbu, gaca, ggov, ggki):
        gps.return_value = 'on'
        gipi.return_value = {'used_memory': u'4872872 KB',
                             'used_cpu_time': u'6911844399 uS',
                             'guest_cpus': u'2',
                             'userid': u'CMABVT',
                             'max_memory': u'8388608 KB'}
        ggbu.return_value = 'rhcos4.13'
        gaca.return_value = [0, 1, 2]
        gaca.assert_not_called()
        ggov.return_value = 'RHEL8.4'
        gaca.assert_not_called()
        kernel_info = 'Linux 4.18.0-305.el8.s390x s390x'
        ggki.return_value = kernel_info
        ggki.assert_not_called()

    @mock.patch("zvmsdk.smtclient.SMTClient.get_image_performance_info")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_get_info_error(self, gps, gipi):
        gps.return_value = 'on'
        gipi.side_effect = exception.ZVMVirtualMachineNotExist(
            zvm_host='fakehost', userid='fakeid')
        self.assertRaises(exception.ZVMVirtualMachineNotExist,
                          self.vmops.get_info, 'fakeid')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_user_direct")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_image_performance_info")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_get_info_shutdown(self, gps, gipi, ggbu, gud, gaca, ggov, ggki):
        gps.return_value = 'off'
        gipi.return_value = None
        ggbu.return_value = ['', '', 'SHUTDOWN']
        gud.return_value = [
            u'USER FAKEUSER DFLTPASS 2048m 2048m G',
            u'INCLUDE PROFILE',
            u'CPU 00 BASE',
            u'CPU 01',
            u'IPL 0100',
            u'NICDEF 1000 TYPE QDIO LAN SYSTEM VSW2 MACID 0E4E8E',
            u'MDISK 0100 3390 34269 3338 OMB1A9 MR', u'']
        gaca.return_value = [0, 1, 2]
        ggov.return_value = 'RHEL8.4'
        kernel_info = 'Linux 4.18.0-305.el8.s390x s390x'
        ggki.return_value = kernel_info
        vm_info = self.vmops.get_info('fakeid')
        gps.assert_called_once_with('fakeid')
        gud.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        ggov.assert_called_once_with('fakeid')
        ggki.assert_called_once_with('fakeid')
        self.assertEqual(vm_info['power_state'], 'off')
        self.assertEqual(vm_info['max_mem_kb'], 2097152)
        self.assertEqual(vm_info['mem_kb'], 0)
        self.assertEqual(vm_info['num_cpu'], 2)
        self.assertEqual(vm_info['cpu_time_us'], 0)
        self.assertEqual(vm_info['online_cpu_num'], 3)
        self.assertEqual(vm_info['os_distro'], 'RHEL8.4')
        self.assertEqual(vm_info['kernel_info'], kernel_info)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_user_direct")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_image_performance_info")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_get_info_get_uid_failed(self, gps, gipi, ggbu, gud):
        gps.return_value = 'off'
        gipi.return_value = None
        ggbu.return_value = ['', '', 'NOTEXIST']
        gud.side_effect = exception.ZVMVirtualMachineNotExist(userid='fakeid',
                                                        zvm_host='fakehost')
        self.assertRaises(exception.ZVMVirtualMachineNotExist,
                          self.vmops.get_info, 'fakeid')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    def test_get_os_details(self, ggov, ggki):
        ggov.return_value = 'RHEL8.4'
        kernel_info = 'Linux 4.18.0-305.el8.s390x s390x'
        ggki.return_value = kernel_info

        os_details = self.vmops.get_os_details('fakeid')

        ggov.assert_called_once_with('fakeid')
        ggki.assert_called_once_with('fakeid')
        self.assertEqual(os_details['os_distro'], 'RHEL8.4')
        self.assertEqual(os_details['kernel_info'], kernel_info)

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    def test_get_os_details_empty_values(self, ggov, ggki):
        ggov.return_value = ''
        ggki.return_value = ''

        os_details = self.vmops.get_os_details('fakeid')

        ggov.assert_called_once_with('fakeid')
        ggki.assert_called_once_with('fakeid')
        self.assertEqual(os_details['os_distro'], '')
        self.assertEqual(os_details['kernel_info'], '')

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    def test_get_os_details_smt_failed(self, ggov, ggki, mock_log):
        ggov.side_effect = exception.SDKSMTRequestFailed(
            results={'response': ['Connection timeout error']},
            msg="SMT request failed"
        )
        ggki.return_value = 'Linux 4.18.0-305.el8.s390x s390x'

        os_details = self.vmops.get_os_details('fakeid')

        ggov.assert_called_once_with('fakeid')
        ggki.assert_not_called()
        mock_log.error.assert_called_once()
        self.assertEqual(os_details['os_distro'], '')
        self.assertEqual(os_details['kernel_info'], '')

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_kernel_info")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_get_os_version")
    def test_get_os_details_kernel_failed(self, ggov, ggki, mock_log):
        ggov.return_value = 'RHEL8.4'
        ggki.side_effect = exception.SDKSMTRequestFailed(
            results={'response': ['Failed to get kernel info']},
            msg="SMT request failed"
        )

        os_details = self.vmops.get_os_details('fakeid')

        ggov.assert_called_once_with('fakeid')
        ggki.assert_called_once_with('fakeid')
        mock_log.error.assert_called_once()
        self.assertEqual(os_details['os_distro'], 'RHEL8.4')
        self.assertEqual(os_details['kernel_info'], '')

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num(self, gaca, ggbu):
        ggbu.return_value = ['fakeid', 'other_info', 'rhel8', 'more_info']
        gaca.return_value = [0, 1, 2, 3]

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        self.assertEqual(cpu_count, 4)

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_rhcos_guest(self, gaca, ggbu):
        ggbu.return_value = ['fakeid', 'other_info', 'RHCOS4.8', 'more_info']

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_not_called()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_rhcos_lowercase(self, gaca, ggbu):
        ggbu.return_value = ['fakeid', 'other_info', 'rhcos4.13', 'more_info']

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_not_called()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_db_failed(self, gaca, ggbu, mock_log):
        ggbu.side_effect = ValueError("Database connection error")

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_not_called()
        mock_log.error.assert_called_once()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_index_error(self, gaca, ggbu, mock_log):
        ggbu.return_value = ['fakeid', 'only_two_fields']

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_not_called()
        mock_log.error.assert_called_once()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_smt_failed(self, gaca, ggbu, mock_log):
        ggbu.return_value = ['fakeid', 'other_info', 'rhel8', 'more_info']
        gaca.side_effect = exception.SDKSMTRequestFailed(
            results={'response': ['CPU query failed']},
            msg="SMT request failed"
        )

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        mock_log.error.assert_called_once()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_empty_cpu_list(self, gaca, ggbu):
        ggbu.return_value = ['fakeid', 'other_info', 'rhel8', 'more_info']
        gaca.return_value = []

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_single_cpu(self, gaca, ggbu):
        ggbu.return_value = ['fakeid', 'other_info', 'rhel8', 'more_info']
        gaca.return_value = [0]

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_called_once_with('fakeid')
        self.assertEqual(cpu_count, 1)

    @mock.patch("zvmsdk.vmops.LOG")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_active_cpu_addrs")
    def test_get_online_cpu_num_type_error(self, gaca, ggbu, mock_log):
        ggbu.return_value = ['fakeid', 'other_info', None, 'more_info']

        cpu_count = self.vmops.get_online_cpu_num('fakeid')

        ggbu.assert_called_once_with('fakeid')
        gaca.assert_not_called()
        mock_log.error.assert_called_once()
        self.assertEqual(cpu_count, 0)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_disks_info")
    def test_get_disks_info(self, get_disks_info):
        minidisks = [{'vdev': '0100',
                      'rdev': '6018',
                      'access_type': 'R/W',
                      'device_type': '3390',
                      'device_size': 29128,
                      'device_units': 'Cylinders',
                      'volume_label': 'VM6018'}]
        get_disks_info.return_value = minidisks
        ret = self.vmops.get_disks_info('fakeid')
        first_minidisk = ret['minidisks'][0]
        self.assertEqual(first_minidisk['device_size'], 29128)
        self.assertEqual(first_minidisk['device_units'], 'Cylinders')

    @mock.patch("zvmsdk.smtclient.SMTClient.get_adapters_info")
    def test_get_adapters_info(self, adapters_info):
        adapters = [{u'lan_owner': u'SYSTEM',
                     u'adapter_address': u'1000',
                     u'lan_name': u'VSC12345',
                     u'adapter_status': u'02',
                     u'mac_address': u'02:55:36:5D:48:57',
                     u'mac_ip_version': u'4',
                     u'mac_ip_address': u'9.152.85.152'}]
        adapters_info.return_value = adapters
        ret = self.vmops.get_adapters_info('fakeid')
        self.assertEqual(ret['adapters'][0]['mac_ip_address'], u'9.152.85.152')

    @mock.patch("zvmsdk.smtclient.SMTClient._get_image_last_access_time")
    @mock.patch("zvmsdk.database.ImageDbOperator.image_query_record")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_deploy")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_get_os_distro")
    def test_guest_deploy(self, image_get_os_distro, deploy_image_to_vm,
                          img_query, get_atime):
        image_get_os_distro.return_value = 'fake-distro'
        get_atime.return_value = 1581910539.3330014
        img_query.return_value = [{'imageosdistro': 'rhel8.9'}]
        self.vmops.guest_deploy('fakevm', 'fakeimg',
                                '/test/transport.tgz')
        image_get_os_distro.assert_called_once_with('fakeimg')
        deploy_image_to_vm.assert_called_with('fakevm', 'fakeimg',
                                              '/test/transport.tgz', None,
                                              None, False)

    @mock.patch("zvmsdk.smtclient.SMTClient._get_image_last_access_time")
    @mock.patch('zvmsdk.vmops.VMOps.set_hostname')
    @mock.patch("zvmsdk.database.ImageDbOperator.image_query_record")
    @mock.patch("zvmsdk.smtclient.SMTClient.guest_deploy")
    def test_guest_deploy_sethostname(self, deploy_image_to_vm, img_query,
                                      set_hostname, get_atime):
        fake_hostname = 'fakehost'
        img_query.return_value = [{'imageosdistro': 'rhel8.9'}]
        get_atime.return_value = 1581910539.3330014
        self.vmops.guest_deploy('fakevm', 'fakeimg',
                                hostname=fake_hostname)
        deploy_image_to_vm.assert_called_with('fakevm', 'fakeimg', None, None,
                                              None, False)
        img_query.assert_called_once_with('fakeimg')
        set_hostname.assert_called_once_with('fakevm', fake_hostname,
                                             'rhel8.9')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_capture")
    def test_guest_capture(self, guest_capture):
        self.vmops.guest_capture('fakevm', 'fakeimg')
        guest_capture.assert_called_once_with('fakevm', 'fakeimg',
                                              capture_type = 'rootonly',
                                              compress_level = 6)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_user_direct")
    def test_get_definition_info(self, get_user_direct):
        get_user_direct.return_value = [
            'line1',
            'NICDEF 1000 TYPE QDIO LAN SYSTEM VSWITCH']

        self.vmops.get_definition_info("fake_user_id", nic_coupled='1000')
        get_user_direct.assert_called_with("fake_user_id")

    @mock.patch("zvmsdk.smtclient.SMTClient.delete_vm")
    def test_delete_vm(self, delete_vm):
        userid = 'userid'
        self.vmops.delete_vm(userid)
        delete_vm.assert_called_once_with(userid)

    @mock.patch("zvmsdk.smtclient.SMTClient.execute_cmd")
    def test_execute_cmd(self, execute_cmd):
        userid = 'userid'
        cmdStr = 'ls'
        self.vmops.execute_cmd(userid, cmdStr)
        execute_cmd.assert_called_once_with(userid, cmdStr)

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_stop")
    def test_guest_stop(self, gs):
        userid = 'userid'
        self.vmops.guest_stop(userid)
        gs.assert_called_once_with(userid)

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_stop")
    def test_guest_stop_with_timeout(self, gs):
        userid = 'userid'
        gs.return_value = u'off'
        self.vmops.guest_stop(userid, timeout=300, poll_interval=10)
        gs.assert_called_once_with(userid, timeout=300, poll_interval=10)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_vm_list")
    def test_guest_list(self, get_vm_list):
        self.vmops.guest_list()
        get_vm_list.assert_called_once_with()

    @mock.patch("zvmsdk.smtclient.SMTClient.add_mdisks")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_user_direct")
    def test_create_disks(self, gud, amds):
        user_direct = ['USER TEST TEST',
                       'MDISK 100 3390',
                       'MDISK 101 3390']
        gud.return_value = user_direct

        self.vmops.create_disks('userid', [])
        gud.assert_called_once_with('userid')
        amds.assert_called_once_with('userid', [], '0102')

    @mock.patch("zvmsdk.smtclient.SMTClient.add_mdisks")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_user_direct")
    def test_create_disks_200(self, gud, amds):
        user_direct = ['USER TEST TEST',
                       'MDISK 100 3390',
                       'MDISK 200 3390']
        gud.return_value = user_direct
        self.vmops.create_disks('userid', [])

        gud.assert_called_once_with('userid')
        amds.assert_called_once_with('userid', [], '0201')

    @mock.patch("zvmsdk.smtclient.SMTClient.remove_mdisks")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    def test_delete_disks(self, gps, rmd):
        gps.return_value = 'off'
        self.vmops.delete_disks('userid', ['101', '102'])
        rmd.assert_called_once_with('userid', ['101', '102'])

    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    def test_delete_disks_active(self, gps):
        gps.return_value = 'on'
        self.assertRaises(exception.SDKFunctionNotImplementError,
                          self.vmops.delete_disks, 'userid', ['101', '102'])
        gps.assert_called_once_with('userid')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_reboot")
    def test_guest_reboot(self, guest_reboot):
        self.vmops.guest_reboot('cbi00063')
        guest_reboot.assert_called_once_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.guest_reset")
    def test_guest_reset(self, guest_reset):
        self.vmops.guest_reset('cbi00063')
        guest_reset.assert_called_once_with('cbi00063')

    @mock.patch("zvmsdk.smtclient.SMTClient.live_resize_cpus")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_resize_cpus(self, power_state, do_resize):
        userid = 'testuid'
        cpu_cnt = 3
        cpu_share = 'RELATIVE 100'
        power_state.return_value = 'on'
        self.vmops.live_resize_cpus(userid, cpu_cnt, cpu_share)
        power_state.assert_called_once_with(userid)
        do_resize.assert_called_once_with(userid, cpu_cnt, cpu_share)

    @mock.patch("zvmsdk.smtclient.SMTClient.live_resize_cpus")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_resize_cpus_guest_inactive(self, power_state, do_resize):
        userid = 'testuid'
        cpu_cnt = 3
        cpu_share = 'RELATIVE 100'
        power_state.return_value = 'off'
        self.assertRaises(exception.SDKConflictError,
                          self.vmops.live_resize_cpus, userid, cpu_cnt, cpu_share)
        power_state.assert_called_once_with(userid)
        do_resize.assert_not_called()

    @mock.patch("zvmsdk.smtclient.SMTClient.resize_cpus")
    def test_resize_cpus(self, do_resize):
        userid = 'testuid'
        cpu_cnt = 3
        cpu_share = 'RELATIVE 100'
        self.vmops.resize_cpus(userid, cpu_cnt, cpu_share)
        do_resize.assert_called_once_with(userid, cpu_cnt, cpu_share)

    @mock.patch("zvmsdk.smtclient.SMTClient.live_resize_memory")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_resize_memory(self, power_state, do_resize):
        userid = 'testuid'
        size = '1g'
        power_state.return_value = 'on'
        self.vmops.live_resize_memory(userid, size)
        power_state.assert_called_once_with(userid)
        do_resize.assert_called_once_with(userid, size)

    @mock.patch("zvmsdk.smtclient.SMTClient.live_resize_memory")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_resize_memory_guest_inactive(self, power_state, do_resize):
        userid = 'testuid'
        size = '1g'
        power_state.return_value = 'off'
        self.assertRaises(exception.SDKConflictError,
                          self.vmops.live_resize_memory, userid, size)
        power_state.assert_called_once_with(userid)
        do_resize.assert_not_called()

    @mock.patch("zvmsdk.smtclient.SMTClient.resize_memory")
    def test_resize_memory(self, do_resize):
        userid = 'testuid'
        size = '1g'
        self.vmops.resize_memory(userid, size)
        do_resize.assert_called_once_with(userid, size)

    @mock.patch("zvmsdk.smtclient.SMTClient.live_migrate_move")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_migrate_vm(self, power_state, live_migrate_vm):
        userid = 'testuid'
        destination = 'testssi'
        parms = {}
        action = "move"
        power_state.return_value = 'on'
        self.vmops.live_migrate_vm(userid, destination, parms, action)
        power_state.assert_called_once_with(userid)
        live_migrate_vm.assert_called_once_with(userid, destination,
                                                    parms)

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest(self, mock_rename, power_state, nl_remove, nl_add,
                          rename_path):
        power_state.return_value = 'off'
        mock_rename.return_value = ['Done']
        res = self.vmops.rename_guest('testuid', 'newuid')
        power_state.assert_called_once_with('TESTUID')
        mock_rename.assert_called_once_with('TESTUID', 'NEWUID')
        rename_path.assert_called_once_with('TESTUID', 'NEWUID')
        nl_remove.assert_called_once_with(self.vmops._namelist, 'TESTUID')
        nl_add.assert_called_once_with(self.vmops._namelist, 'NEWUID')
        self.assertEqual(res, {'old_userid': 'TESTUID', 'new_userid': 'NEWUID'})

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_folder_move_failed(self, mock_rename, power_state,
                                             nl_remove, nl_add, rename_path):
        # the directory is already renamed, so a folder move failure is
        # only logged and the namelist is still updated
        power_state.return_value = 'off'
        mock_rename.return_value = ['Done']
        rename_path.side_effect = OSError('disk full')
        res = self.vmops.rename_guest('testuid', 'newuid')
        nl_remove.assert_called_once_with(self.vmops._namelist, 'TESTUID')
        nl_add.assert_called_once_with(self.vmops._namelist, 'NEWUID')
        self.assertEqual(res, {'old_userid': 'TESTUID', 'new_userid': 'NEWUID'})

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_local_update_failed(self, mock_rename, power_state,
                                              nl_remove, nl_add,
                                              rename_path):
        # rs=18: the directory is renamed, so the guest folder and the
        # namelist follow it, and the original error still reaches the caller
        power_state.return_value = 'off'
        mock_rename.side_effect = exception.SDKGuestOperationError(
            rs=18, userid='TESTUID', new_userid='NEWUID',
            step='fcp table', msg='db error', done='guests table')
        with self.assertRaises(exception.SDKGuestOperationError) as cm:
            self.vmops.rename_guest('testuid', 'newuid')
        self.assertEqual(18, cm.exception.results['rs'])
        rename_path.assert_called_once_with('TESTUID', 'NEWUID')
        nl_remove.assert_called_once_with(self.vmops._namelist, 'TESTUID')
        nl_add.assert_called_once_with(self.vmops._namelist, 'NEWUID')

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_local_update_failed_sync_failed(
            self, mock_rename, power_state, nl_remove, nl_add, rename_path):
        # a failure of the sync must not hide the rs=18 error
        power_state.return_value = 'off'
        mock_rename.side_effect = exception.SDKGuestOperationError(
            rs=18, userid='TESTUID', new_userid='NEWUID',
            step='fcp table', msg='db error', done='guests table')
        rename_path.side_effect = OSError('disk full')
        nl_remove.side_effect = exception.SDKSMTRequestFailed(
            {'rc': 1, 'rs': 1}, 'namelist failed')
        with self.assertRaises(exception.SDKGuestOperationError) as cm:
            self.vmops.rename_guest('testuid', 'newuid')
        self.assertEqual(18, cm.exception.results['rs'])
        # the add is still tried after the remove failed
        nl_add.assert_called_once_with(self.vmops._namelist, 'NEWUID')

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_namelist_failed(self, mock_rename, power_state,
                                          nl_remove, nl_add, rename_path):
        # without an earlier error the namelist failure is reported, as
        # before
        power_state.return_value = 'off'
        mock_rename.return_value = ['Done']
        nl_remove.side_effect = exception.SDKSMTRequestFailed(
            {'rc': 1, 'rs': 1}, 'namelist failed')
        self.assertRaises(exception.SDKSMTRequestFailed,
                          self.vmops.rename_guest, 'testuid', 'newuid')

    @mock.patch("zvmsdk.utils.PathUtils.rename_guest_path")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_failed(self, mock_rename, power_state, nl_remove,
                                 nl_add, rename_path):
        power_state.return_value = 'off'
        mock_rename.side_effect = exception.SDKSMTRequestFailed({'rs': 1}, 'failed')
        self.assertRaises(exception.SDKSMTRequestFailed,
                          self.vmops.rename_guest, 'testuid', 'newuid')
        # nothing else is touched when the rename failed
        rename_path.assert_not_called()
        nl_remove.assert_not_called()
        nl_add.assert_not_called()

    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_add")
    @mock.patch("zvmsdk.smtclient.SMTClient.namelist_remove")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_power_state")
    @mock.patch("zvmsdk.smtclient.SMTClient.image_rename_dm")
    def test_rename_guest_not_powered_off(self, mock_rename, power_state,
                                          nl_remove, nl_add):
        power_state.return_value = 'on'
        self.assertRaises(exception.SDKConflictError,
                          self.vmops.rename_guest, 'testuid', 'newuid')
        mock_rename.assert_not_called()
        nl_remove.assert_not_called()
        nl_add.assert_not_called()

    @mock.patch("zvmsdk.smtclient.SMTClient.live_migrate_test")
    @mock.patch('zvmsdk.vmops.VMOps.get_power_state')
    def test_live_migrate_test(self, power_state, live_migrate_vm):
        userid = 'testuid'
        destination = 'testssi'
        parms = {}
        action = "test"
        power_state.return_value = 'on'
        self.vmops.live_migrate_vm(userid, destination, parms, action)
        power_state.assert_called_once_with(userid)
        live_migrate_vm.assert_called_once_with(userid, destination)

    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.utils.PathUtils.get_guest_temp_path')
    @mock.patch.object(dist.rhel7, 'get_extend_partition_cmds')
    @mock.patch("zvmsdk.dist.LinuxDistManager.get_linux_dist")
    def test_guest_grow_root_volume(self, get_dist, get_dist_cmds,
                                  tmp_path, punch_file):
        userid = "FAKE_USERID"
        os_version = "RHEL7.8"
        get_dist.return_value = dist.rhel7
        get_dist_cmds.return_value = "fake_cmds"
        tmp_inst_dir = tempfile.mkdtemp(prefix=userid,
                                        dir='/tmp')
        tmp_path.return_value = tmp_inst_dir
        self.vmops.guest_grow_root_volume(userid, os_version)
        get_dist.assert_called_once_with(os_version)
        get_dist_cmds.assert_called_once_with()
        tmp_path.assert_called_once_with(userid)
        punch_file.assert_called_once_with(userid,
                                           ("%s/gpartvol.sh" % tmp_inst_dir),
                                           "X")
