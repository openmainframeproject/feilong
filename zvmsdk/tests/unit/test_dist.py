#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2017,2021 IBM Corp.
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
import os

from jinja2 import Template
from zvmsdk import dist
from zvmsdk import smtclient
from zvmsdk.tests.unit import base


class ChzdevTestCase(base.SDKTestCase):

    def test_chzdev_qeth_enable(self):
        # chzdev cannot set layer2 on an online device: for a device that
        # is already online, only the persistent configuration is written
        self.assertEqual(
            'if [ "$(cat /sys/bus/ccw/devices/0.0.0ffe/online 2> /dev/null)"'
            ' = 1 ]; then '
            'chzdev -p -e qeth 0.0.0ffe:0.0.0fff:0.0.1000 layer2=1; else '
            'chzdev -e qeth 0.0.0ffe:0.0.0fff:0.0.1000 layer2=1; fi\n',
            dist._chzdev_qeth_enable('0FFE', '0FFF', '1000'))


class RHEL7TestCase(base.SDKTestCase):

    @classmethod
    def setUpClass(cls):
        super(RHEL7TestCase, cls).setUpClass()
        cls.os_version = 'redhat7.2'

    def setUp(self):
        super(RHEL7TestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.linux_dist = self.dist_manager.get_linux_dist(self.os_version)()

    def test_create_network_configuration_files(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000',
               'mtu': 1600}]
        file_path = '/etc/sysconfig/network-scripts/'
        first = False
        files_and_cmds = self.linux_dist.create_network_configuration_files(
                             file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual('DEVICE="enccw0.0.1000"', cfg_str[0])
        self.assertEqual('BROADCAST="192.168.95.255"', cfg_str[2])
        self.assertEqual('GATEWAY="192.168.95.1"', cfg_str[3])
        self.assertEqual('IPADDR="192.168.95.10"', cfg_str[4])
        self.assertEqual('MTU="1600"', cfg_str[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str[13])

    def test_create_network_configuration_files_multi_nics(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000',
               'mtu': 1600},
              {'ip_addr': '192.168.96.11',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.96.1',
               'cidr': "192.168.96.0/24",
               'nic_vdev': '1003',
               'mtu': 1500}]
        file_path = '/etc/sysconfig/network-scripts/'
        first = False
        files_and_cmds = self.linux_dist.create_network_configuration_files(
                             file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual('DEVICE="enccw0.0.1000"', cfg_str[0])
        self.assertEqual('BROADCAST="192.168.95.255"', cfg_str[2])
        self.assertEqual('GATEWAY="192.168.95.1"', cfg_str[3])
        self.assertEqual('IPADDR="192.168.95.10"', cfg_str[4])
        self.assertEqual('MTU="1600"', cfg_str[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str[13])

        cfg_str2 = net_conf_files[1][1].split('\n')
        self.assertEqual('DEVICE="enccw0.0.1003"', cfg_str2[0])
        self.assertEqual('BROADCAST="192.168.96.255"', cfg_str2[2])
        self.assertEqual('GATEWAY=""', cfg_str2[3])
        self.assertEqual('IPADDR="192.168.96.11"', cfg_str2[4])
        self.assertEqual('MTU="1500"', cfg_str2[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str2[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str2[13])

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_attach_configuration_cmds(self, get_template,
                                                  template_render):

        """ RHEL7 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        self.linux_dist.get_volume_attach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point)
        # check function called assertions
        get_template.assert_called_once_with("volumeops",
                                             "rhel7_attach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz')

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_1(self,
                                                    get_template,
                                                    template_render):

        """ RHEL7 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 2
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 2)
        get_template.assert_called_once_with("volumeops",
                                             "rhel7_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=0)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_2(self,
                                                    get_template,
                                                    template_render):

        """ RHEL7 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections < 1
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 0)
        get_template.assert_called_once_with("volumeops",
                                             "rhel7_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=1)

    def test_set_zfcp_config_files(self):
        """ RHEL7 """
        pass

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '/etc/sysconfig/network-scripts/ifcfg-enc112',
            self.linux_dist.get_neth_configuration_file('enc112'))


class RHEL8TestCase(base.SDKTestCase):

    @classmethod
    def setUpClass(cls):
        super(RHEL8TestCase, cls).setUpClass()
        cls.os_version = 'redhat8.1'

    def setUp(self):
        super(RHEL8TestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.linux_dist = self.dist_manager.get_linux_dist(self.os_version)()

    def test_create_network_configuration_files(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'dns_addr': ['9.0.2.1', '9.0.3.1'],
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 8000}]
        file_path = '/etc/sysconfig/network-scripts/'
        first = False
        files_and_cmds = self.linux_dist.create_network_configuration_files(
            file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual('DEVICE="enc1000"', cfg_str[0])
        self.assertEqual('BROADCAST="192.168.95.255"', cfg_str[2])
        self.assertEqual('GATEWAY="192.168.95.1"', cfg_str[3])
        self.assertEqual('IPADDR="192.168.95.10"', cfg_str[4])
        self.assertEqual('MTU="8000"', cfg_str[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str[13])

    def test_create_network_configuration_files_multi_nics(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000',
               'mtu': 1600},
              {'ip_addr': '192.168.96.11',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.96.1',
               'cidr': "192.168.96.0/24",
               'nic_vdev': '1003',
               'mtu': 1500}]
        file_path = '/etc/sysconfig/network-scripts/'
        first = False
        files_and_cmds = self.linux_dist.create_network_configuration_files(
                             file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual('DEVICE="enc1000"', cfg_str[0])
        self.assertEqual('BROADCAST="192.168.95.255"', cfg_str[2])
        self.assertEqual('GATEWAY="192.168.95.1"', cfg_str[3])
        self.assertEqual('IPADDR="192.168.95.10"', cfg_str[4])
        self.assertEqual('MTU="1600"', cfg_str[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str[13])

        cfg_str2 = net_conf_files[1][1].split('\n')
        self.assertEqual('DEVICE="enc1003"', cfg_str2[0])
        self.assertEqual('BROADCAST="192.168.96.255"', cfg_str2[2])
        self.assertEqual('GATEWAY=""', cfg_str2[3])
        self.assertEqual('IPADDR="192.168.96.11"', cfg_str2[4])
        self.assertEqual('MTU="1500"', cfg_str2[11])
        self.assertEqual('DNS1="9.0.2.1"', cfg_str2[12])
        self.assertEqual('DNS2="9.0.3.1"', cfg_str2[13])

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_attach_configuration_cmds(self, get_template,
                                                  template_render):

        """ RHEL8 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        self.linux_dist.get_volume_attach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point)
        # check function called assertions
        get_template.assert_called_once_with("volumeops",
                                             "rhel8_attach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz')

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_1(self,
                                                    get_template,
                                                    template_render):

        """ RHEL8 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 2
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 2)
        get_template.assert_called_once_with("volumeops",
                                             "rhel8_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=0)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_2(self,
                                                    get_template,
                                                    template_render):

        """ RHEL8 """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 0
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 0)
        get_template.assert_called_once_with("volumeops",
                                             "rhel8_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=1)

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '/etc/sysconfig/network-scripts/ifcfg-enc112',
            self.linux_dist.get_neth_configuration_file('enc112'))


class RHCOS4TestCase(base.SDKTestCase):

    @classmethod
    def setUpClass(cls):
        super(RHCOS4TestCase, cls).setUpClass()
        cls.os_version = 'rhcos4'
        os.makedirs("/tmp/FakeID")

    def setUp(self):
        super(RHCOS4TestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.linux_dist = self.dist_manager.get_linux_dist(self.os_version)()
        self._smtclient = smtclient.SMTClient()

    @mock.patch.object(smtclient.SMTClient, 'get_guest_path')
    def test_create_coreos_parameter(self, guest_path):
        network_info = [{'nic_vdev': '1000',
                        'ip_addr': '10.10.0.217',
                        'gateway_addr': '10.10.0.1',
                        'dns_addr': ['10.10.0.250', '10.10.0.51'],
                        'mac_addr': 'fa:16:3e:7a:1b:87',
                        'cidr': '10.10.0.0/24',
                        'nic_id': 'adca70f3-8509-44d4-92d4-2c1c14b3f25e',
                        'mtu': '1000'}]
        userid = "FakeID"
        guest_path.return_value = "/tmp/FakeID"
        res = self.linux_dist.create_coreos_parameter(network_info, userid)
        self.assertEqual(res, "10.10.0.217::10.10.0.1:24:FakeID:enc1000:none:"
                              "10.10.0.250:10.10.0.51;1000")

    def test_create_coreos_parameter_no_mtu(self):
        # the MTU is optional: without it, the parameter used to fail with
        # KeyError, and the deployment with "No such file" (fixed_ip_param)
        network_info = [{'nic_vdev': '1000',
                         'ip_addr': '10.10.0.217',
                         'gateway_addr': '10.10.0.1',
                         'dns_addr': ['10.10.0.250'],
                         'cidr': '10.10.0.0/24'}]
        res = self.linux_dist.create_coreos_parameter(network_info, "FakeID")
        self.assertEqual(res, "10.10.0.217::10.10.0.1:24:FakeID:enc1000:none:"
                              "10.10.0.250:;1500")

    @mock.patch.object(smtclient.SMTClient, 'get_guest_path')
    def test_read_coreos_parameter(self, guest_path):
        guest_path.return_value = "/tmp/FakeID"
        userid = "FakeID"
        network_info = [{'nic_vdev': '1000',
                        'ip_addr': '10.10.0.217',
                        'gateway_addr': '10.10.0.1',
                        'dns_addr': ['10.10.0.250', '10.10.0.51'],
                        'mac_addr': 'fa:16:3e:7a:1b:87',
                        'cidr': '10.10.0.0/24',
                        'nic_id': 'adca70f3-8509-44d4-92d4-2c1c14b3f25e',
                        'mtu': '1000'}]
        self.linux_dist.create_coreos_parameter_temp_file(network_info, userid)
        param = self.linux_dist.read_coreos_parameter(userid)
        self.assertEqual(param,
                         '10.10.0.217::10.10.0.1:24:FakeID:'
                         'enc1000:none:10.10.0.250:10.10.0.51;1000')

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '',
            self.linux_dist.get_neth_configuration_file('enc112'))


class SLESTestCase(base.SDKTestCase):

    @classmethod
    def setUpClass(cls):
        super(SLESTestCase, cls).setUpClass()

    def setUp(self):
        super(SLESTestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.sles12_dist = self.dist_manager.get_linux_dist('sles12')()
        self.sles15_dist = self.dist_manager.get_linux_dist('sles15')()

    def test_create_network_configuration_files(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 8000}]
        file_path = '/etc/sysconfig/network/'
        first = False
        files_and_cmds = self.sles15_dist.create_network_configuration_files(
            file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual("BOOTPROTO='static'", cfg_str[0])
        self.assertEqual("IPADDR='192.168.95.10'", cfg_str[1])
        self.assertEqual("NETMASK='255.255.255.0'", cfg_str[2])
        self.assertEqual("BROADCAST='192.168.95.255'", cfg_str[3])
        self.assertEqual("NAME='OSA Express Network card (1000)'", cfg_str[5])
        self.assertEqual("MTU='8000'", cfg_str[6])

    def test_create_network_configuration_files_multi_nics(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 8000},
                           {'ip_addr': '192.168.96.11',
                            'dns_addr': ['9.0.2.1', '9.0.3.1'],
                            'gateway_addr': '192.168.96.1',
                            'cidr': "192.168.96.0/24",
                            'nic_vdev': '1003',
                            'mtu': 1500}]
        file_path = '/etc/sysconfig/network/'
        first = False
        files_and_cmds = self.sles15_dist.create_network_configuration_files(
            file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        cfg_str = net_conf_files[0][1].split('\n')
        self.assertEqual("BOOTPROTO='static'", cfg_str[0])
        self.assertEqual("IPADDR='192.168.95.10'", cfg_str[1])
        self.assertEqual("NETMASK='255.255.255.0'", cfg_str[2])
        self.assertEqual("BROADCAST='192.168.95.255'", cfg_str[3])
        self.assertEqual("NAME='OSA Express Network card (1000)'", cfg_str[5])
        self.assertEqual("MTU='8000'", cfg_str[6])

        cfg_str2 = net_conf_files[1][1].split('\n')
        self.assertEqual("BOOTPROTO='static'", cfg_str2[0])
        self.assertEqual("IPADDR='192.168.96.11'", cfg_str2[1])
        self.assertEqual("NETMASK='255.255.255.0'", cfg_str2[2])
        self.assertEqual("BROADCAST='192.168.96.255'", cfg_str2[3])
        self.assertEqual("NAME='OSA Express Network card (1003)'", cfg_str2[5])
        self.assertEqual("MTU='1500'", cfg_str2[6])

    def test_create_network_configuration_files_chzdev(self):
        # the qeth device is configured with chzdev, which writes the
        # 41-qeth udev rule of the distribution: no 51-qeth rule of our own
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000'}]
        for sles_dist in (self.sles12_dist, self.sles15_dist):
            (net_conf_files, net_conf_cmds,
             clean_cmd, net_enable_cmd) = \
                sles_dist.create_network_configuration_files(
                    '/etc/sysconfig/network/', guest_networks, True,
                    active=False)
            self.assertEqual([], [f for f, c in net_conf_files
                                  if 'qeth' in f])
            self.assertIn(dist._chzdev_qeth_enable('1000', '1001', '1002'),
                          net_conf_cmds)
            self.assertNotIn('qeth_configure', net_conf_cmds)
            self.assertIn('0.0.1000,0.0.1001,0.0.1002',
                          net_conf_cmds)

    def test_get_clean_command(self):
        # the rules inherited from the source guest of the image are
        # removed, as well as those written by older versions of Feilong
        self.assertIn('rm -f /etc/udev/rules.d/41-qeth-0.0.* '
                      '/etc/udev/rules.d/51-qeth-0.0.*\n',
                      self.sles15_dist._get_clean_command())

    def test_delete_vdev_info(self):
        cmd = self.sles15_dist.delete_vdev_info('A00')
        self.assertIn('rm -f /etc/udev/rules.d/51-qeth-0.0.a00.rules\n'
                      'chzdev -d qeth 0.0.0a00:0.0.0a01:0.0.0a02\n', cmd)
        self.assertIn("sed -i '/0.0.0a00/d' "
                      "/etc/udev/rules.d/70-persistent-net.rules\n", cmd)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_attach_configuration_cmds(self, get_template,
                                                  template_render):

        """ SLES """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        self.sles15_dist.get_volume_attach_configuration_cmds(fcp_list, wwpns,
                                                              lun, multipath,
                                                              mount_point)
        # check function called assertions
        get_template.assert_called_once_with("volumeops",
                                             "sles_attach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz')

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_1(self,
                                                    get_template,
                                                    template_render):

        """ SLES """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 2
        self.sles15_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                              lun, multipath,
                                                              mount_point, 2)
        get_template.assert_called_once_with(
            "volumeops",
            "sles_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=0)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_2(self,
                                                    get_template,
                                                    template_render):

        """ SLES """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 0 and is_last_volume shoud be 1
        self.sles15_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                              lun, multipath,
                                                              mount_point, 0)
        get_template.assert_called_once_with(
            "volumeops",
            "sles_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                target_filename='sdz',
                                                is_last_volume=1)

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '/etc/sysconfig/network/ifcfg-enc112',
            self.sles12_dist.get_neth_configuration_file('enc112'))
        self.assertEqual(
            '/etc/sysconfig/network/ifcfg-enc112',
            self.sles15_dist.get_neth_configuration_file('enc112'))


class UbuntuVersionsTestCase(base.SDKTestCase):

    def test_get_linux_dist(self):
        dist_manager = dist.LinuxDistManager()
        for os_version, cls in (('ubuntu20.04', dist.ubuntu20),
                                ('ubuntu22.04.3', dist.ubuntu22),
                                ('ubuntu24.04', dist.ubuntu24),
                                ('ubuntu26.04', dist.ubuntu26)):
            linux_dist = dist_manager.get_linux_dist(os_version)
            self.assertIs(linux_dist, cls)
            self.assertTrue(issubclass(linux_dist, dist.LinuxNetplanDist))


class NetplanDHCPTestCase(base.SDKTestCase):
    """netplan: DHCP and interfaces without MTU"""

    def _config(self, guest_networks):
        linux_dist = dist.LinuxDistManager().get_linux_dist('ubuntu24')()
        net_conf_files = linux_dist.create_network_configuration_files(
            '/etc/netplan/', guest_networks, True, active=False)[0]
        return net_conf_files[0][1]['network']['ethernets']

    def test_dhcp(self):
        ethernets = self._config([{'method': 'dhcp', 'nic_vdev': '1000',
                                   'mac_addr': '02:00:00:ab:cd:ef'}])
        self.assertEqual({'enc1000': {'dhcp4': True}}, ethernets)

    def test_dhcp_with_mtu(self):
        ethernets = self._config([{'method': 'dhcp', 'nic_vdev': '1000',
                                   'mtu': 1500}])
        self.assertEqual({'enc1000': {'dhcp4': True, 'mtu': '1500'}},
                         ethernets)

    def test_static_without_mtu(self):
        ethernets = self._config([{'ip_addr': '192.168.95.10',
                                   'cidr': '192.168.95.0/24',
                                   'nic_vdev': '1000'}])
        self.assertEqual({'enc1000': {'addresses': ['192.168.95.10/24']}},
                         ethernets)


class NetplanBootTestCase(base.SDKTestCase):
    """netplan: first boot and mode of the configuration file"""

    def setUp(self):
        super(NetplanBootTestCase, self).setUp()
        self.linux_dist = dist.LinuxDistManager().get_linux_dist(
            'ubuntu26.04')()

    def test_no_netplan_apply_before_networkd(self):
        contents = self.linux_dist.get_znetconfig_contents()
        self.assertIn('if systemctl -q is-active systemd-networkd; then\n'
                      '  netplan apply\n'
                      'else\n'
                      '  netplan generate\n'
                      'fi\n', contents)

    def test_configuration_file_mode(self):
        clean_cmd = self.linux_dist.create_network_configuration_files(
            '/etc/netplan/', [{'method': 'dhcp', 'nic_vdev': '1000'}],
            True, active=False)[2]
        self.assertEqual(
            '\nrm -f /etc/netplan/*.yaml\n'
            'install -m 600 /dev/null '
            '/etc/netplan/00-zvmguestconfigure-config.yaml\n',
            clean_cmd)

    def test_qeth_devices_persistent(self):
        cmd_strings = self.linux_dist.create_network_configuration_files(
            '/etc/netplan/', [{'method': 'dhcp', 'nic_vdev': '1000'},
                              {'method': 'dhcp', 'nic_vdev': '0FFE'}],
            True, active=False)[1]
        self.assertEqual(
            dist._chzdev_qeth_enable('1000', '1001', '1002') +
            dist._chzdev_qeth_enable('0ffe', '0fff', '1000'),
            cmd_strings)


class UBUNTU20TestCase(base.SDKTestCase):

    @classmethod
    def setUpClass(cls):
        super(UBUNTU20TestCase, cls).setUpClass()

    def setUp(self):
        super(UBUNTU20TestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.linux_dist = self.dist_manager.get_linux_dist('ubuntu20')()

    def test_create_network_configuration_files(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'dns_addr': ['9.0.2.1', '9.0.3.1'],
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 6000}]
        file_path = '/etc/netplan/'
        first = True
        files_and_cmds = self.linux_dist.create_network_configuration_files(
            file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        ret = net_conf_files[0][1]
        expect = {'network':
                        {'ethernets':
                            {'enc1000':
                                {'addresses': ['192.168.95.10/24'],
                                'routes': [{'to': '0.0.0.0/0',
                                            'via': '192.168.95.1'}],
                                'mtu': '6000',
                                'nameservers':
                                    {'addresses': ['9.0.2.1', '9.0.3.1']}
                                }
                            },
                        'version': 2
                        }
                    }
        self.assertEqual(ret, expect)

    def test_create_network_configuration_files_multi_nics(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'dns_addr': ['9.0.2.1', '9.0.3.1'],
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 6000},
                           {'ip_addr': '192.168.96.11',
                            'dns_addr': ['9.0.2.1', '9.0.3.1'],
                            'gateway_addr': '192.168.96.1',
                            'cidr': "192.168.96.0/24",
                            'nic_vdev': '1003',
                            'mtu': 1500}]
        file_path = '/etc/netplan/'
        first = True
        files_and_cmds = self.linux_dist.create_network_configuration_files(
            file_path, guest_networks, first, active=False)
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = files_and_cmds
        ret = net_conf_files[0][1]
        expect = {'network':
                        {'ethernets':
                            {'enc1000':
                                {'addresses': ['192.168.95.10/24'],
                                'routes': [{'to': '0.0.0.0/0',
                                            'via': '192.168.95.1'}],
                                'mtu': '6000',
                                'nameservers':
                                    {'addresses': ['9.0.2.1', '9.0.3.1']}
                                },
                             'enc1003':
                                {'addresses': ['192.168.96.11/24'],
                                'mtu': '1500',
                                'nameservers':
                                    {'addresses': ['9.0.2.1', '9.0.3.1']}
                                }
                            },
                        'version': 2
                        }
                    }
        self.assertEqual(ret, expect)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_attach_configuration_cmds(self, get_template,
                                                  template_render):

        """ UBUNTU """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0026000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        self.linux_dist.get_volume_attach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point)
        # check function called assertions
        get_template.assert_called_once_with("volumeops",
                                             "ubuntu_attach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0026000000000000',
                                                lun_id=38,
                                                target_filename='sdz')

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_1(self,
                                                    get_template,
                                                    template_render):

        """ UBUNTU """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0100000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 2
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 2)
        get_template.assert_called_once_with(
                "volumeops",
                "ubuntu_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0100000000000000',
                                                lun_id='0x0100000000000000',
                                                target_filename='sdz',
                                                is_last_volume=0)

    @mock.patch('jinja2.Template.render')
    @mock.patch('zvmsdk.dist.LinuxDist.get_template')
    def test_get_volume_detach_configuration_cmds_2(self,
                                                    get_template,
                                                    template_render):

        """ UBUNTU """
        fcp_list = '1fc5 2fc5'
        wwpns = '0x5005076812341234 0x5005076812345678'
        lun = '0x0100000000000000'
        multipath = True
        mount_point = '/dev/sdz'
        get_template.return_value = Template('fake template {{fcp}}')
        # connections == 0
        self.linux_dist.get_volume_detach_configuration_cmds(fcp_list, wwpns,
                                                             lun, multipath,
                                                             mount_point, 0)
        get_template.assert_called_once_with("volumeops",
                                             "ubuntu_detach_volume.j2")
        template_render.assert_called_once_with(fcp_list='1fc5 2fc5',
                                                wwpns=wwpns,
                                                lun='0x0100000000000000',
                                                lun_id='0x0100000000000000',
                                                target_filename='sdz',
                                                is_last_volume=1)

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '/etc/netplan/60-neth-enc112.yaml',
            self.linux_dist.get_neth_configuration_file('enc112'))


class NetworkManagerTestCase(base.SDKTestCase):
    """RHEL 9, RHEL 10 and SLES 16: NetworkManager keyfiles"""

    @classmethod
    def setUpClass(cls):
        super(NetworkManagerTestCase, cls).setUpClass()

    def setUp(self):
        super(NetworkManagerTestCase, self).setUp()
        self.dist_manager = dist.LinuxDistManager()
        self.sles16_dist = self.dist_manager.get_linux_dist('sles16.0')()

    def test_get_linux_dist(self):
        for os_version, cls in (('rhel9.7', dist.rhel9),
                                ('rhel10.1', dist.rhel10),
                                ('sles16', dist.sles16),
                                ('sles16.1', dist.sles16)):
            linux_dist = self.dist_manager.get_linux_dist(os_version)
            self.assertIs(linux_dist, cls)
            self.assertTrue(issubclass(linux_dist,
                                       dist.LinuxNetworkManagerDist))

    def test_create_network_configuration_files_static(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'dns_addr': ['9.0.2.1', '9.0.3.1'],
                           'gateway_addr': '192.168.95.1',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000',
                           'mtu': 8000},
                          {'ip_addr': '192.168.96.11',
                           'gateway_addr': '192.168.96.1',
                           'cidr': "192.168.96.0/24",
                           'nic_vdev': '1003'}]
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = \
            self.sles16_dist.create_network_configuration_files(
                '/tmp/x', guest_networks, True, active=False)

        keyfile = '/etc/NetworkManager/system-connections/enc1000.nmconnection'
        self.assertEqual(keyfile, net_conf_files[0][0])
        self.assertEqual('[connection]\n'
                         'id=enc1000\n'
                         'type=ethernet\n'
                         'autoconnect=true\n'
                         '\n'
                         '[ethernet]\n'
                         'mtu=8000\n'
                         's390-nettype=qeth\n'
                         's390-subchannels=0.0.1000;0.0.1001;0.0.1002;\n'
                         '\n'
                         '[ethernet-s390-options]\n'
                         'layer2=1\n'
                         '\n'
                         '[ipv4]\n'
                         'method=manual\n'
                         'address1=192.168.95.10/24,192.168.95.1\n'
                         'dns=9.0.2.1;9.0.3.1;\n'
                         '\n'
                         '[ipv6]\n'
                         'method=auto\n',
                         net_conf_files[0][1])
        # the default gateway is only set on the first interface
        self.assertIn('address1=192.168.96.11/24\n', net_conf_files[1][1])
        self.assertNotIn('mtu=', net_conf_files[1][1])
        # qeth devices are configured persistently
        self.assertEqual(
            dist._chzdev_qeth_enable('1000', '1001', '1002') +
            dist._chzdev_qeth_enable('1003', '1004', '1005'),
            net_conf_cmds)
        # old keyfiles are removed, new ones are created with mode 0600
        self.assertEqual(
            '\nrm -f /etc/NetworkManager/system-connections/enc*.nmconnection'
            ' /etc/sysconfig/network-scripts/ifcfg-enc*\n'
            'install -m 600 /dev/null ' + keyfile + '\n'
            'install -m 600 /dev/null '
            '/etc/NetworkManager/system-connections/enc1003.nmconnection\n',
            clean_cmd)
        self.assertEqual('', net_enable_cmd)

    def test_create_network_configuration_files_dhcp_active(self):
        guest_networks = [{'method': 'dhcp', 'nic_vdev': '1004'}]
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = \
            self.sles16_dist.create_network_configuration_files(
                '/tmp/x', guest_networks, False, active=True)
        self.assertIn('[ipv4]\nmethod=auto\n', net_conf_files[0][1])
        self.assertNotIn('address1', net_conf_files[0][1])
        # not the first configuration: no removal of the old keyfiles
        self.assertEqual(
            'install -m 600 /dev/null '
            '/etc/NetworkManager/system-connections/enc1004.nmconnection\n',
            clean_cmd)
        # a DHCP connection is loaded and brought up too
        self.assertEqual('nmcli connection reload\n'
                         'nmcli connection up enc1004\n',
                         net_enable_cmd)

    def test_create_network_configuration_files_static_active(self):
        guest_networks = [{'ip_addr': '192.168.95.10',
                           'cidr': "192.168.95.0/24",
                           'nic_vdev': '1000'},
                          {'ip_addr': '192.168.96.11',
                           'cidr': "192.168.96.0/24",
                           'nic_vdev': '1003'}]
        (net_conf_files, net_conf_cmds,
         clean_cmd, net_enable_cmd) = \
            self.sles16_dist.create_network_configuration_files(
                '/tmp/x', guest_networks, False, active=True)
        # a single reload for all the interfaces
        self.assertEqual('nmcli connection reload\n'
                         'nmcli connection up enc1000\n'
                         'nmcli connection up enc1003\n',
                         net_enable_cmd)

    def test_get_znetconfig_contents(self):
        contents = self.sles16_dist.get_znetconfig_contents()
        self.assertIn('znetconf -A', contents)
        self.assertIn('nmcli connection reload', contents)
        self.assertNotIn('wicked', contents)

    def test_delete_vdev_info(self):
        self.assertEqual('rm -f /etc/sysconfig/network-scripts/ifcfg-enc0a00\n'
                         'chzdev -d qeth 0.0.0a00:0.0.0a01:0.0.0a02\n'
                         'if systemctl -q is-active NetworkManager; then\n'
                         '  nmcli connection reload\n'
                         'fi\n',
                         self.sles16_dist.delete_vdev_info('A00'))

    def test_get_network_configuration_files(self):
        self.assertEqual(
            '/etc/NetworkManager/system-connections/enc1000.nmconnection',
            self.sles16_dist.get_network_configuration_files('1000'))

    def test_vendor_specific(self):
        rhel10_dist = self.dist_manager.get_linux_dist('rhel10')()
        self.assertIn('rd.zfcp=0.0.1a00',
                      rhel10_dist.get_scp_string('/dev/sda2', '1a00',
                                                 '5005', '0000'))
        self.assertIn('zfcp.device=0.0.1a00',
                      self.sles16_dist.get_scp_string('/dev/sda2', '1a00',
                                                      '5005', '0000'))
        self.assertEqual('rhel8', rhel10_dist._volume_template)
        self.assertEqual('sles', self.sles16_dist._volume_template)

    def test_get_neth_cfg(self):
        network = {'ip_addr': '10.0.0.5', 'gateway_addr': '10.0.0.1',
                   'cidr': '10.0.0.0/24'}
        filename, cfg_str = self.sles16_dist.get_neth_cfg(network, 'enc110')
        self.assertEqual(
            '/etc/NetworkManager/system-connections/enc110.nmconnection',
            filename)
        self.assertIn('interface-name=enc110\n', cfg_str)
        self.assertNotIn('s390', cfg_str)
        # the NETH keyfile is unchanged since #989
        self.assertNotIn('[ipv6]', cfg_str)
        self.assertIn('address1=10.0.0.5/24,10.0.0.1\n', cfg_str)

    def test_get_neth_configuration_file(self):
        self.assertEqual(
            '/etc/NetworkManager/system-connections/enc112.nmconnection',
            self.sles16_dist.get_neth_configuration_file('enc112'))


class OSVersionSchemaTestCase(base.SDKTestCase):
    """The os_version schema accepts the supported versions only"""

    def _valid(self, os_version):
        import jsonschema
        from zvmsdk.sdkwsgi.validation import parameter_types
        try:
            jsonschema.validate(os_version, parameter_types.os_version)
            return True
        except jsonschema.ValidationError:
            return False

    def test_supported(self):
        for os_version in ('rhel7.9', 'RHEL8', 'rhel9.7', 'rhel10.1',
                           'redhat7', 'sles12sp5', 'sles15.6', 'SLES16',
                           'sles16.1', 'suse15sp7', 'ubuntu20.04',
                           'ubuntu22.04.5', 'ubuntu24.04', 'ubuntu26.04',
                           'rhcos4.12'):
            self.assertTrue(self._valid(os_version), os_version)

    def test_unsupported(self):
        for os_version in ('rhel6.7', 'redhat6', 'sles11sp4', 'suse11',
                           'ubuntu16.04', 'ubuntu25.04', 'ubuntu25.10',
                           'debian12'):
            self.assertFalse(self._valid(os_version), os_version)


class SLES15ZnetconfigTestCase(base.SDKTestCase):
    """get_znetconfig_contents() without a previous configuration"""

    def test_get_znetconfig_contents_on_deletion(self):
        # delete_network_configuration() calls it on a fresh instance
        sles15_dist = dist.LinuxDistManager().get_linux_dist('sles15')()
        contents = sles15_dist.get_znetconfig_contents()
        self.assertIn('wicked ifreload all', contents)
        # the DNS configuration of the guest is not touched
        self.assertNotIn('NETCONFIG_DNS_STATIC_SERVERS', contents)

    def test_get_znetconfig_contents_without_dns(self):
        sles15_dist = dist.LinuxDistManager().get_linux_dist('sles15')()
        sles15_dist.create_network_configuration_files(
            '/tmp/x', [{'ip_addr': '192.168.95.10',
                        'cidr': '192.168.95.0/24',
                        'nic_vdev': '1000'}], True)
        contents = sles15_dist.get_znetconfig_contents()
        self.assertIn("sed -i '/^\\s*NETCONFIG_DNS_STATIC_SERVERS=\"/d'",
                      contents)
        self.assertNotIn('echo', contents)


class ResolvConfTestCase(base.SDKTestCase):
    """/etc/resolv.conf written by the per-interface mechanisms"""

    guest_networks = [{'ip_addr': '192.168.95.10', 'cidr': '192.168.95.0/24',
                       'dns_addr': ['9.0.2.1', '9.0.3.1'], 'nic_vdev': '1000'},
                      {'ip_addr': '192.168.96.11', 'cidr': '192.168.96.0/24',
                       'dns_addr': ['9.0.2.1', '9.0.4.1'], 'nic_vdev': '1003'}]

    def _files(self, os_version):
        linux_dist = dist.LinuxDistManager().get_linux_dist(os_version)()
        net_conf_files = linux_dist.create_network_configuration_files(
            '/tmp/x', self.guest_networks, True, active=False)[0]
        return dict(net_conf_files)

    def test_each_server_once(self):
        for os_version in ('rhel8', 'sles15'):
            self.assertEqual('nameserver 9.0.2.1\n'
                             'nameserver 9.0.3.1\n'
                             'nameserver 9.0.4.1\n',
                             self._files(os_version)['/etc/resolv.conf'])

    def test_not_written_with_networkmanager(self):
        for os_version in ('rhel9', 'rhel10', 'sles16'):
            self.assertNotIn('/etc/resolv.conf', self._files(os_version))
