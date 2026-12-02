#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2017,2018 IBM Corp.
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
import shutil

from zvmsdk.tests.unit import base
from zvmsdk import dist
from zvmsdk import exception
from zvmsdk import networkops


class SDKNetworkOpsTestCase(base.SDKTestCase):

    def setUp(self):
        self.networkops = networkops.get_networkops()

    def _dist(self, os_version):
        return dist.LinuxDistManager().get_linux_dist(os_version)()

    @mock.patch('zvmsdk.smtclient.SMTClient.create_nic')
    def test_create_nic(self, create_nic):
        self.networkops.create_nic("fakeid", '1000', 'Fake_nic_id',
                                   active=True)
        create_nic.assert_called_with("fakeid", vdev='1000',
                                      nic_id='Fake_nic_id',
                                      mac_addr=None, active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.get_vswitch_list')
    def test_get_vswitch_list(self, get_vswitch_list):
        self.networkops.get_vswitch_list()
        get_vswitch_list.assert_called_with()

    @mock.patch('zvmsdk.smtclient.SMTClient.couple_nic_to_vswitch')
    def test_couple_nic_to_vswitch(self, couple_nic_to_vswitch):
        self.networkops.couple_nic_to_vswitch("fake_userid", "nic_vdev",
                                              "fake_VS_name",
                                              active=True, vlan_id=5)
        couple_nic_to_vswitch.assert_called_with("fake_userid",
                                                 "nic_vdev",
                                                 "fake_VS_name",
                                                 vlan_id=5,
                                                 active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.uncouple_nic_from_vswitch')
    def test_uncouple_nic_from_vswitch(self, uncouple_nic_from_vswitch):
        self.networkops.uncouple_nic_from_vswitch("fake_userid",
                                                  "nic_vdev",
                                                  True)
        uncouple_nic_from_vswitch.assert_called_with("fake_userid",
                                                     "nic_vdev",
                                                     active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.add_vswitch')
    def test_add_vswitch(self, add_vswitch):
        self.networkops.add_vswitch("fakename", "fakerdev",
                                    controller='*',
                                    connection='CONNECT',
                                    network_type='ETHERNET',
                                    router="NONROUTER", vid='UNAWARE',
                                    port_type='ACCESS', gvrp='GVRP',
                                    queue_mem=8, native_vid=2, persist=False)
        add_vswitch.assert_called_with("fakename", rdev="fakerdev",
                                       controller='*', connection='CONNECT',
                                       network_type='ETHERNET',
                                       router="NONROUTER",
                                       vid='UNAWARE', port_type='ACCESS',
                                       gvrp='GVRP', queue_mem=8,
                                       native_vid=2, persist=False)

    @mock.patch('zvmsdk.smtclient.SMTClient.grant_user_to_vswitch')
    def test_grant_user_to_vswitch(self, grant_user):
        self.networkops.grant_user_to_vswitch("vswitch_name", "userid")
        grant_user.assert_called_with("vswitch_name", "userid")

    @mock.patch('zvmsdk.smtclient.SMTClient.revoke_user_from_vswitch')
    def test_revoke_user_from_vswitch(self, revoke_user):
        self.networkops.revoke_user_from_vswitch("vswitch_name", "userid")
        revoke_user.assert_called_with("vswitch_name", "userid")

    @mock.patch('zvmsdk.smtclient.SMTClient.set_vswitch_port_vlan_id')
    def test_set_vswitch_port_vlan_id(self, set_vswitch):
        self.networkops.set_vswitch_port_vlan_id("vswitch_name",
                                                 "userid", "vlan_id")
        set_vswitch.assert_called_with("vswitch_name", "userid", "vlan_id")

    @mock.patch('zvmsdk.smtclient.SMTClient.set_vswitch')
    def test_set_vswitch(self, set_vswitch):
        self.networkops.set_vswitch("vswitch_name", grant_userid='fake_id')
        set_vswitch.assert_called_with("vswitch_name", grant_userid='fake_id')

    @mock.patch('zvmsdk.smtclient.SMTClient.delete_vswitch')
    def test_delete_vswitch(self, delete_vswitch):
        self.networkops.delete_vswitch("vswitch_name", True)
        delete_vswitch.assert_called_with("vswitch_name", True)

    @mock.patch('zvmsdk.smtclient.SMTClient.delete_nic')
    def test_delete_nic(self, delete_nic):
        self.networkops.delete_nic("userid", "vdev", True)
        delete_nic.assert_called_with("userid", "vdev",
                                      active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.get_nic_info')
    def test_get_nic_info(self, get_nic_info):
        self.networkops.get_nic_info(userid='testid', vswitch='VSWITCH')
        get_nic_info.assert_called_with(userid='testid', nic_id=None,
                                        vswitch='VSWITCH')

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.update_guestdb_with_net_set')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_first_network_config')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    def test_network_configuration(self, temp_path, is_first, doscript, punch,
                                   update_guestdb, execute_cmd, rmtree):
        userid = 'fakeid'
        os_version = 'rhel7.2'
        network_info = []
        network_file_path = '/tmp'
        active_cmds = 'execute command'
        network_doscript = 'file'

        temp_path.return_value = network_file_path
        is_first.return_value = True
        doscript.return_value = (network_doscript, active_cmds)
        rmtree.return_value = None

        self.networkops.network_configuration(userid, os_version, network_info,
                              active=True)
        temp_path.assert_called_with(userid)
        is_first.assert_called_with(userid)
        doscript.assert_called_with(userid, os_version, network_info,
                                    network_file_path, True, active=True)
        punch.assert_called_with(userid, network_doscript, "X")
        update_guestdb.assert_called_with(userid)
        execute_cmd.assert_called_with(userid, active_cmds)

    @mock.patch('zvmsdk.dist.LinuxDistManager.get_linux_dist')
    @mock.patch.object(dist.rhel7, 'create_network_configuration_files')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_znetconfig')
    @mock.patch('zvmsdk.networkops.NetworkOPS._add_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_invokeScript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_network_doscript')
    def test_generate_network_doscript_not_active(self, doscript, invokeScript,
                                    add_file, znetconfig, config, linux_dist):
        net_conf_files = [('target1', 'content1')]
        net_cmd_file = [('target2', 'content2')]
        net_conf_cmds = ''
        clean_cmd = ''
        net_enable = ''
        userid = 'fakeid'
        os_version = 'rhel7.2'
        network_info = []
        first = False
        network_file_path = '/tmp'
        files_and_cmds = net_conf_files, net_conf_cmds, clean_cmd, net_enable
        files_map = []
        files_map.append({'target_path': 'target1',
                        'source_file': "0000"})
        files_map.append({'target_path': 'target2',
                        'source_file': "0001"})
        linux_dist.return_value = dist.rhel7
        config.return_value = files_and_cmds
        znetconfig.return_value = net_cmd_file
        add_file.return_value = None
        invokeScript.return_value = None
        doscript.return_value = 'result1'

        r1, r2 = self.networkops._generate_network_doscript(userid,
                                    os_version, network_info,
                                    network_file_path, first, active=False)
        linux_dist.assert_called_with(os_version)
        config.assert_called_with(network_file_path, network_info,
                                  first, active=False)
        invokeScript.assert_called_with(network_file_path, clean_cmd,
                                        files_map, znetconfig=True)
        doscript.assert_called_with(network_file_path)

        self.assertEqual(r1, 'result1')
        self.assertEqual(r2, '')

    @mock.patch('zvmsdk.dist.LinuxDistManager.get_linux_dist')
    @mock.patch.object(dist.rhel7, 'create_network_configuration_files')
    @mock.patch.object(dist.rhel7, 'create_active_net_interf_cmd')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_znetconfig')
    @mock.patch('zvmsdk.networkops.NetworkOPS._add_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_invokeScript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_network_doscript')
    def test_generate_network_doscript_active(self, doscript, invokeScript,
                                    add_file, znetconfig, active_cmd,
                                    config, linux_dist):
        net_conf_files = [('target1', 'content1')]
        net_cmd_file = [('target2', 'content2')]
        active_net_cmd = 'create_active_net_interf_cmd'
        net_conf_cmds = ''
        clean_cmd = ''
        net_enable = ''
        userid = 'fakeid'
        os_version = 'rhel7.2'
        network_info = []
        first = False
        network_file_path = '/tmp'
        files_and_cmds = net_conf_files, net_conf_cmds, clean_cmd, net_enable
        files_map = []
        files_map.append({'target_path': 'target1',
                        'source_file': "0000"})
        files_map.append({'target_path': 'target2',
                        'source_file': "0001"})
        linux_dist.return_value = dist.rhel7
        config.return_value = files_and_cmds
        active_cmd.return_value = active_net_cmd
        znetconfig.return_value = net_cmd_file
        add_file.return_value = None
        invokeScript.return_value = None
        doscript.return_value = 'result1'

        r1, r2 = self.networkops._generate_network_doscript(userid,
                                    os_version, network_info,
                                    network_file_path, first, active=True)
        linux_dist.assert_called_with(os_version)
        config.assert_called_with(network_file_path, network_info,
                                  first, active=True)
        invokeScript.assert_called_with(network_file_path, clean_cmd,
                                        files_map, znetconfig=True)
        doscript.assert_called_with(network_file_path)

        self.assertEqual(r1, 'result1')
        self.assertEqual(r2, active_net_cmd)

    @mock.patch('zvmsdk.smtclient.SMTClient.query_vswitch')
    def test_vswitch_query(self, query_vswitch):
        self.networkops.vswitch_query("vswitch_name")
        query_vswitch.assert_called_with("vswitch_name")

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._add_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_znetconfig')
    @mock.patch.object(dist.rhel7, 'get_network_configuration_files')
    @mock.patch.object(dist.rhel7, 'delete_vdev_info')
    @mock.patch.object(dist.rhel7, 'create_active_net_interf_cmd')
    @mock.patch('zvmsdk.dist.LinuxDistManager.get_linux_dist')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    def test_delete_network_configuration(self, temp_path, linux_dist,
                                          active_cmd, delete_vdev,
                                          get_netconf_files, znetconfig,
                                          add_file, punch, execute_cmd,
                                          rmtree):
        userid = 'fakeid'
        os_version = 'rhel7.2'
        vdev = '1000'

        net_cmd_file = [('target', 'content')]
        active_net_cmd = 'create_active_net_interf_cmd'
        delete_vdev_info = 'delete_vdev_info'
        get_network_configuration_files = 'network_conf_file'
        network_file_path = '/tmp'

        temp_path.return_value = network_file_path
        linux_dist.return_value = dist.rhel7
        active_cmd.return_value = active_net_cmd
        delete_vdev.return_value = delete_vdev_info
        get_netconf_files.return_value = get_network_configuration_files
        znetconfig.return_value = net_cmd_file
        add_file.return_value = None
        rmtree.return_value = None

        self.networkops.delete_network_configuration(userid, os_version, vdev,
                              active=True)
        temp_path.assert_called_with(userid)
        linux_dist.assert_called_with(os_version)
        get_netconf_files.assert_called_with(vdev)
        delete_vdev.assert_called_with(vdev)
        punch.assert_called_with(userid, '/tmp/DEL1000.sh', "X")
        execute_cmd.assert_called_with(userid, active_net_cmd)

    @mock.patch('zvmsdk.smtclient.SMTClient.dedicate_OSA')
    def test_dedicate_OSA(self, dedicate_OSA):
        self.networkops.dedicate_OSA("fakeid", 'F000', vdev='1000',
                                     active=True)
        dedicate_OSA.assert_called_with("fakeid", 'F000', vdev='1000',
                                        active=True)

    # ------------------------------------------------------------------
    # zdirect_network_configuration
    # ------------------------------------------------------------------
    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.guest_reboot')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_zdirect_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_nonrhcos(
            self, mock_is_rhcos, mock_intf, mock_temp_path,
            mock_doscript, mock_punch,
            mock_execute_cmd, mock_reboot, mock_rmtree):
        """Non-RHCOS path punches the doscript, reboots."""
        mock_is_rhcos.return_value = False
        mock_intf.return_value = 'enc110'
        mock_temp_path.return_value = '/tmp/fakepath'
        mock_doscript.return_value = ('/tmp/fakepath/doscript', 'svc_cmd')
        mock_rmtree.return_value = None

        network = {'ip_addr': '192.168.1.10',
                   'gateway_addr': '192.168.1.1',
                   'cidr': '192.168.1.0/24'}
        mock_manager = mock.Mock()
        mock_manager.attach_mock(mock_execute_cmd, 'execute_cmd')
        mock_manager.attach_mock(mock_reboot, 'guest_reboot')
        self.networkops.zdirect_network_configuration(
            'fakeid', 'rhel7', '00000110', network, active=True)

        # the service must be started (and finish) before the reboot
        self.assertEqual(
            [mock.call.execute_cmd('fakeid', 'svc_cmd'),
             mock.call.guest_reboot('fakeid')],
            mock_manager.mock_calls)
        mock_intf.assert_called_with('fakeid', '00000110')
        mock_doscript.assert_called_once_with(
            'fakeid', 'enc110', mock.ANY, network, '/tmp/fakepath',
            active=True)
        self.assertIsInstance(mock_doscript.call_args[0][2], dist.rhel7)
        mock_punch.assert_called_once_with(
            'fakeid', '/tmp/fakepath/doscript', 'X')
        mock_execute_cmd.assert_called_once_with('fakeid', 'svc_cmd')
        mock_reboot.assert_called_once_with('fakeid')
        mock_rmtree.assert_called_once_with('/tmp/fakepath')

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.guest_reboot')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_zdirect_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_not_active(
            self, mock_is_rhcos, mock_intf, mock_temp_path,
            mock_doscript, mock_punch,
            mock_execute_cmd, mock_reboot, mock_rmtree):
        """active=False: execute_cmd and reboot are both skipped."""
        mock_is_rhcos.return_value = False
        mock_intf.return_value = 'enc110'
        mock_temp_path.return_value = '/tmp/fakepath'
        mock_doscript.return_value = ('/tmp/fakepath/doscript', '')
        mock_rmtree.return_value = None

        network = {'method': 'dhcp'}
        self.networkops.zdirect_network_configuration(
            'fakeid', 'rhel7', '00000110', network, active=False)

        mock_execute_cmd.assert_not_called()
        mock_reboot.assert_not_called()

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.guest_reboot')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_zdirect_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_default_no_reboot(
            self, mock_is_rhcos, mock_intf, mock_temp_path,
            mock_doscript, mock_punch,
            mock_execute_cmd, mock_reboot, mock_rmtree):
        """active defaults to False: nothing is executed, no reboot."""
        mock_is_rhcos.return_value = False
        mock_intf.return_value = 'enc110'
        mock_temp_path.return_value = '/tmp/fakepath'
        mock_doscript.return_value = ('/tmp/fakepath/doscript', '')

        self.networkops.zdirect_network_configuration(
            'fakeid', 'rhel7', '00000110', {'method': 'dhcp'})

        mock_punch.assert_called_once()
        mock_execute_cmd.assert_not_called()
        mock_reboot.assert_not_called()

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_zdirect_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_cleanup_on_generate_error(
            self, mock_is_rhcos, mock_intf, mock_temp_path,
            mock_doscript, mock_punch, mock_rmtree):
        """The temp folder is removed even if doscript generation fails."""
        mock_is_rhcos.return_value = False
        mock_intf.return_value = 'enc110'
        mock_temp_path.return_value = '/tmp/fakepath'
        mock_doscript.side_effect = ValueError('boom')

        self.assertRaises(ValueError,
                          self.networkops.zdirect_network_configuration,
                          'fakeid', 'rhel7', '00000110',
                          {'method': 'dhcp'}, active=True)
        mock_punch.assert_not_called()
        mock_rmtree.assert_called_once_with('/tmp/fakepath')

    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_rhcos(self, mock_is_rhcos):
        """RHCOS is not supported for zdirect_network_configuration."""
        mock_is_rhcos.return_value = True
        network = {'ip_addr': '192.168.1.10', 'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKFunctionNotImplementError,
                          self.networkops.zdirect_network_configuration,
                          'fakeid', 'rhcos4', '00000110', network, active=True)

    @mock.patch.object(shutil, 'rmtree')
    @mock.patch('zvmsdk.smtclient.SMTClient.punch_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._generate_zdirect_network_doscript')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_guest_temp_path')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_zdirect_network_configuration_rhel9_rhel10(
            self, mock_is_rhcos, mock_intf, mock_temp_path, mock_doscript,
            mock_punch, mock_rmtree):
        """RHEL 9 and RHEL 10 are accepted (keyfile based)."""
        mock_is_rhcos.return_value = False
        mock_intf.return_value = 'enc110'
        mock_temp_path.return_value = '/tmp/fakepath'
        mock_doscript.return_value = ('/tmp/fakepath/doscript', '')
        network = {'ip_addr': '192.168.1.10', 'cidr': '192.168.1.0/24'}
        for os_version in ('rhel9', 'rhel9.4', 'rhel10', 'RHEL10.1'):
            mock_punch.reset_mock()
            self.networkops.zdirect_network_configuration(
                'fakeid', os_version, '00000110', network)
            mock_punch.assert_called_once()

    # ------------------------------------------------------------------
    # _generate_zdirect_network_doscript
    # ------------------------------------------------------------------
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_network_doscript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_invokeScript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._add_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_neth_configuration_files')
    def test_generate_zdirect_network_doscript_active(
            self, mock_conf_files, mock_add_file, mock_invoke, mock_doscript):
        """active=True returns doscript path and service command."""
        mock_conf_files.return_value = (
            [('/etc/sysconfig/network-scripts/ifcfg-enc110', 'cfg_content')],
            '')
        mock_doscript.return_value = '/tmp/fakepath/doscript'

        network = {'ip_addr': '192.168.1.10', 'cidr': '192.168.1.0/24'}
        script, cmds = self.networkops._generate_zdirect_network_doscript(
            'fakeid', 'enc110', self._dist('rhel7'),
            network, '/tmp/fakepath',
            active=True)

        self.assertEqual(script, '/tmp/fakepath/doscript')
        self.assertEqual(cmds, 'systemctl start zvmguestconfigure.service')
        mock_conf_files.assert_called_once_with(
            network, mock.ANY, 'enc110')
        self.assertIsInstance(mock_conf_files.call_args[0][1], dist.rhel7)
        mock_invoke.assert_called_once()

    @mock.patch('zvmsdk.networkops.NetworkOPS._create_network_doscript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_invokeScript')
    @mock.patch('zvmsdk.networkops.NetworkOPS._add_file')
    @mock.patch('zvmsdk.networkops.NetworkOPS._create_neth_configuration_files')
    def test_generate_zdirect_network_doscript_not_active(
            self, mock_conf_files, mock_add_file, mock_invoke, mock_doscript):
        """active=False returns doscript path and empty cmds string."""
        mock_conf_files.return_value = (
            [('/etc/sysconfig/network-scripts/ifcfg-enc110', 'cfg_content')],
            '')
        mock_doscript.return_value = '/tmp/fakepath/doscript'

        network = {'method': 'dhcp'}
        script, cmds = self.networkops._generate_zdirect_network_doscript(
            'fakeid', 'enc110', self._dist('rhel7'),
            network, '/tmp/fakepath',
            active=False)

        self.assertEqual(script, '/tmp/fakepath/doscript')
        self.assertEqual(cmds, '')

    # ------------------------------------------------------------------
    # _create_neth_configuration_files — uses real dist classes
    # ------------------------------------------------------------------
    def test_create_neth_configuration_files_rhel_static_full(self):
        """RHEL: static with ip, gateway, cidr, mtu → correct ifcfg content."""
        network = {'ip_addr': '192.168.1.10',
                   'gateway_addr': '192.168.1.1',
                   'cidr': '192.168.1.0/24',
                   'mtu': 1500,
                   'dns_addr': ['9.0.2.1', '9.0.3.1']}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('rhel7'), intf_name='enc110')

        self.assertEqual(len(files), 1)
        path, cfg_str = files[0]
        self.assertEqual(path,
                         '/etc/sysconfig/network-scripts/ifcfg-enc110')
        self.assertIn('BOOTPROTO="static"', cfg_str)
        self.assertIn('IPADDR="192.168.1.10"', cfg_str)
        self.assertIn('GATEWAY="192.168.1.1"', cfg_str)
        self.assertIn('NETMASK="255.255.255.0"', cfg_str)
        self.assertIn('MTU="1500"', cfg_str)
        # NETTYPE is for CCW group devices (qeth); NETH is a PCI device
        self.assertNotIn('NETTYPE', cfg_str)
        self.assertIn('DNS1="9.0.2.1"', cfg_str)
        self.assertIn('DNS2="9.0.3.1"', cfg_str)
        self.assertEqual(dns_cmd, '')

    def test_create_neth_configuration_files_rhel_static_minimal(self):
        """RHEL: static without optional gateway omits GATEWAY."""
        network = {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.0/8'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('rhel7'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertNotIn('GATEWAY', cfg_str)
        self.assertIn('IPADDR="10.0.0.5"', cfg_str)
        self.assertIn('NETMASK="255.0.0.0"', cfg_str)

    def test_create_neth_configuration_files_rhel_slash32_no_broadcast(self):
        """RHEL: /32 has no broadcast address, so BROADCAST is omitted."""
        network = {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.5/32'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('rhel7'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertNotIn('BROADCAST', cfg_str)
        self.assertIn('NETMASK="255.255.255.255"', cfg_str)

    def test_create_neth_configuration_files_rhel_dhcp(self):
        """RHEL: dhcp method — no static IPADDR/GATEWAY/NETMASK fields."""
        network = {'method': 'dhcp'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('rhel7'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('BOOTPROTO="dhcp"', cfg_str)
        self.assertNotIn('IPADDR', cfg_str)
        self.assertNotIn('GATEWAY', cfg_str)
        self.assertNotIn('NETMASK', cfg_str)

    def test_create_neth_configuration_files_rhel9_keyfile_static(self):
        """RHEL 9/10: static → NetworkManager keyfile, mode 0600."""
        network = {'ip_addr': '192.168.1.10',
                   'gateway_addr': '192.168.1.1',
                   'cidr': '192.168.1.0/24',
                   'mtu': 1500,
                   'dns_addr': ['9.0.2.1', '9.0.3.1']}
        for os_version in ('rhel9.4', 'rhel10.0'):
            files, dns_cmd = self.networkops._create_neth_configuration_files(
                network, self._dist(os_version), intf_name='enc110')

            self.assertEqual(len(files), 1)
            path, cfg_str = files[0]
            self.assertEqual(
                path,
                '/etc/NetworkManager/system-connections/enc110.nmconnection')
            self.assertIn('[connection]\n', cfg_str)
            self.assertIn('id=enc110\n', cfg_str)
            self.assertIn('type=ethernet\n', cfg_str)
            self.assertIn('interface-name=enc110\n', cfg_str)
            self.assertIn('autoconnect=true\n', cfg_str)
            self.assertIn('[ethernet]\nmtu=1500\n', cfg_str)
            self.assertIn('[ipv4]\nmethod=manual\n', cfg_str)
            self.assertIn('address1=192.168.1.10/24,192.168.1.1\n', cfg_str)
            self.assertIn('dns=9.0.2.1;9.0.3.1;\n', cfg_str)
            self.assertNotIn('NETTYPE', cfg_str)
            # NetworkManager ignores keyfiles readable by group/others
            self.assertEqual(
                dns_cmd,
                'install -m 600 /dev/null '
                '/etc/NetworkManager/system-connections/'
                'enc110.nmconnection\n')

    def test_create_neth_configuration_files_rhel9_keyfile_dhcp(self):
        """RHEL 9/10: dhcp → method=auto, no address/dns/mtu."""
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            {'method': 'dhcp'}, self._dist('rhel9.4'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('[ipv4]\nmethod=auto\n', cfg_str)
        self.assertNotIn('address1', cfg_str)
        self.assertNotIn('dns=', cfg_str)
        self.assertNotIn('[ethernet]', cfg_str)

    def test_create_neth_configuration_files_rhel9_keyfile_no_gateway(self):
        """RHEL 9/10: static without gateway → address1 has no gateway."""
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.0/8'},
            self._dist('rhel9.4'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('address1=10.0.0.5/8\n', cfg_str)

    def test_create_neth_configuration_files_sles_static(self):
        """SLES: static method → SLES-format ifcfg in /etc/sysconfig/network/."""
        network = {'ip_addr': '10.0.0.5',
                   'gateway_addr': '10.0.0.1',
                   'cidr': '10.0.0.0/24'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('sles12'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertEqual(path, '/etc/sysconfig/network/ifcfg-enc110')
        self.assertIn("BOOTPROTO='static'", cfg_str)
        self.assertIn("IPADDR='10.0.0.5'", cfg_str)
        # wicked does not honour GATEWAY= in ifcfg; the default route goes
        # to ifroute-<intf> like the existing SLES network configuration.
        self.assertNotIn('GATEWAY', cfg_str)
        self.assertNotIn('NETTYPE', cfg_str)
        self.assertIn("STARTMODE='onboot'", cfg_str)
        self.assertEqual(
            files[1],
            ('/etc/sysconfig/network/ifroute-enc110',
             'default 10.0.0.1 - -\n'))
        self.assertEqual(len(files), 2)

    def test_create_neth_configuration_files_sles_no_gateway(self):
        """SLES: no gateway_addr → no ifroute file."""
        network = {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.0/24'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('sles15'), intf_name='enc110')
        self.assertEqual(len(files), 1)

    def test_create_neth_configuration_files_sles_dhcp(self):
        """SLES: dhcp → no ifroute file."""
        network = {'method': 'dhcp'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('sles15'), intf_name='enc110')
        self.assertEqual(len(files), 1)

    def test_create_neth_configuration_files_sles_removes_old_ifroute(self):
        """SLES: a stale ifroute-<intf> is removed before files are written.

        With DHCP or without a gateway no ifroute file is written, so an
        ifroute-<intf> left by an earlier static configuration would keep
        the old default route.
        """
        for network in ({'method': 'dhcp'},
                        {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.0/24'},
                        {'ip_addr': '10.0.0.5', 'cidr': '10.0.0.0/24',
                         'gateway_addr': '10.0.0.1'}):
            files, dns_cmd = self.networkops._create_neth_configuration_files(
                network, self._dist('sles15'), intf_name='enc110')
            self.assertTrue(dns_cmd.startswith(
                'rm -f /etc/sysconfig/network/ifroute-enc110\n'))

    def test_create_neth_configuration_files_sles_dns(self):
        """SLES: dns_addr → NETCONFIG_DNS_STATIC_SERVERS sed commands in dns_cmd.

        Wicked ignores DNS1=/DNS2= in ifcfg files; the correct mechanism is
        NETCONFIG_DNS_STATIC_SERVERS in /etc/sysconfig/network/config.
        The DNS commands are returned in dns_cmd so they run inside
        invokeScript.sh on both first and subsequent deployments.
        """
        network = {'ip_addr': '10.0.0.5',
                   'gateway_addr': '10.0.0.1',
                   'cidr': '10.0.0.0/24',
                   'dns_addr': ['9.0.2.1', '9.0.3.1']}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('sles12'), intf_name='enc110')

        path, cfg_str = files[0]
        # DNS1=/DNS2= must NOT appear in the ifcfg file — wicked ignores them
        self.assertNotIn('DNS1=', cfg_str)
        self.assertNotIn('DNS2=', cfg_str)
        # DNS must be configured via NETCONFIG_DNS_STATIC_SERVERS
        self.assertIn('NETCONFIG_DNS_STATIC_SERVERS', dns_cmd)
        self.assertIn('9.0.2.1', dns_cmd)
        self.assertIn('9.0.3.1', dns_cmd)
        # The sed command must first strip any existing value (idempotent)
        self.assertIn("sed -i", dns_cmd)
        self.assertIn('/etc/sysconfig/network/config', dns_cmd)

    def test_create_neth_configuration_files_sles_no_dns(self):
        """SLES: no dns_addr → no NETCONFIG_DNS_STATIC_SERVERS in dns_cmd."""
        network = {'ip_addr': '10.0.0.5',
                   'gateway_addr': '10.0.0.1',
                   'cidr': '10.0.0.0/24'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('sles12'), intf_name='enc110')

        self.assertNotIn('NETCONFIG_DNS_STATIC_SERVERS', dns_cmd)

    def test_create_neth_configuration_files_rhel_dns_not_in_clean_cmd(self):
        """RHEL: dns_addr → DNS1=/DNS2= in the ifcfg file, NOT in dns_cmd."""
        network = {'ip_addr': '10.0.0.5',
                   'cidr': '10.0.0.0/24',
                   'dns_addr': ['9.0.2.1']}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('rhel8'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('DNS1="9.0.2.1"', cfg_str)
        # RHEL uses DNS1= in ifcfg; dns_cmd should carry no DNS commands
        self.assertNotIn('NETCONFIG_DNS_STATIC_SERVERS', dns_cmd)

    def test_create_neth_configuration_files_ubuntu16_static(self):
        """Ubuntu16: static method → /etc/network/interfaces.d/ format."""
        network = {'ip_addr': '192.168.2.5',
                   'gateway_addr': '192.168.2.1',
                   'cidr': '192.168.2.0/24',
                   'dns_addr': ['8.8.8.8']}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu16'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertEqual(path, '/etc/network/interfaces.d/enc110')
        self.assertIn('iface enc110 inet static', cfg_str)
        self.assertIn('address 192.168.2.5', cfg_str)
        self.assertIn('gateway 192.168.2.1', cfg_str)
        self.assertIn('dns-nameservers 8.8.8.8', cfg_str)
        self.assertNotIn('mtu', cfg_str)

    def test_create_neth_configuration_files_ubuntu16_no_gateway(self):
        """Ubuntu16: no gateway/broadcast → those lines are omitted."""
        network = {'ip_addr': '192.168.2.5', 'cidr': '192.168.2.5/32'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu16'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('address 192.168.2.5', cfg_str)
        self.assertNotIn('gateway', cfg_str)
        self.assertNotIn('broadcast', cfg_str)

    def test_create_neth_configuration_files_ubuntu16_with_mtu(self):
        """Ubuntu16: writes mtu line only when mtu is provided."""
        network = {'ip_addr': '192.168.2.5',
                    'gateway_addr': '192.168.2.1',
                    'cidr': '192.168.2.0/24',
                    'mtu': 1492}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu16'), intf_name='enc110')

        path, cfg_str = files[0]
        self.assertIn('mtu 1492\n', cfg_str)

    def test_create_neth_configuration_files_ubuntu20_static(self):
        """Ubuntu20: static method → Netplan YAML dict in /etc/netplan/."""
        network = {'ip_addr': '192.168.3.5',
                   'gateway_addr': '192.168.3.1',
                   'cidr': '192.168.3.0/24',
                   'mtu': 1500}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu20'), intf_name='enc110')

        path, cfg = files[0]
        self.assertEqual(path, '/etc/netplan/60-neth-enc110.yaml')
        self.assertIsInstance(cfg, dict)
        self.assertEqual(cfg['network']['version'], 2)
        eth = cfg['network']['ethernets']['enc110']
        self.assertIn('192.168.3.5/24', eth['addresses'])
        self.assertEqual(eth['routes'],
                          [{'to': '0.0.0.0/0', 'via': '192.168.3.1'}])
        self.assertNotIn('gateway4', eth)
        self.assertEqual(eth['mtu'], 1500)

    def test_create_neth_configuration_files_ubuntu20_file_mode(self):
        """Ubuntu20+: the netplan file is pre-created as 0600."""
        for os_version in ('ubuntu20.04', 'ubuntu22.04', 'ubuntu24.04',
                           'ubuntu25.04'):
            files, dns_cmd = self.networkops._create_neth_configuration_files(
                {'method': 'dhcp'}, self._dist(os_version),
                intf_name='enc110')
            self.assertEqual(
                dns_cmd,
                'install -m 600 /dev/null /etc/netplan/60-neth-enc110.yaml\n')

    def test_create_neth_configuration_files_ubuntu16_no_file_cmd(self):
        """Ubuntu16 (ifupdown) needs no mode handling."""
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            {'method': 'dhcp'}, self._dist('ubuntu16'), intf_name='enc110')
        self.assertEqual(dns_cmd, '')

    def test_create_neth_configuration_files_ubuntu20_no_gateway(self):
        """Ubuntu20: no gateway_addr omits gateway4 and routes."""
        network = {'ip_addr': '192.168.3.5', 'cidr': '192.168.3.0/24'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu20'), intf_name='enc110')

        path, cfg = files[0]
        eth = cfg['network']['ethernets']['enc110']
        self.assertEqual(eth['addresses'], ['192.168.3.5/24'])
        self.assertNotIn('gateway4', eth)
        self.assertNotIn('routes', eth)

    def test_create_neth_configuration_files_ubuntu20_dhcp(self):
        """Ubuntu20: uppercase DHCP method → dhcp4: True in Netplan YAML."""
        network = {'method': 'DHCP'}
        files, dns_cmd = self.networkops._create_neth_configuration_files(
            network, self._dist('ubuntu20'), intf_name='enc110')

        path, cfg = files[0]
        eth = cfg['network']['ethernets']['enc110']
        self.assertTrue(eth.get('dhcp4'))

    @mock.patch('zvmsdk.smtclient.SMTClient.attach_pcif')
    def test_attach_pcif(self, attach_pcif):
        self.networkops.attach_pcif("fakeid", '00000112', active=True)
        attach_pcif.assert_called_with("fakeid", '00000112', active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.detach_pcif')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info',
                create=True)
    def _zdirect_delete(self, os_version, intf_name, intf_info, execute_cmd,
                        detach_pcif):
        intf_info.return_value = intf_name
        self.networkops.zdirect_delete_network_configuration(
            "fakeid", os_version, '00000112', active=True)
        intf_info.assert_called_once_with("fakeid", '00000112')
        detach_pcif.assert_called_once_with("fakeid", '00000112', active=True)
        return execute_cmd

    def test_zdirect_delete_network_configuration_rhel(self):
        execute_cmd = self._zdirect_delete('rhel8', 'enc112')
        execute_cmd.assert_called_once_with(
            "fakeid", 'rm -f /etc/sysconfig/network-scripts/ifcfg-enc112')

    def test_zdirect_delete_network_configuration_rhel9_nmconnection(self):
        execute_cmd = self._zdirect_delete('rhel9.2', 'enc112')
        execute_cmd.assert_called_once_with(
            "fakeid",
            'rm -f /etc/NetworkManager/system-connections/enc112.nmconnection')

    def test_zdirect_delete_network_configuration_sles(self):
        execute_cmd = self._zdirect_delete('sles15sp4', 'enc112')
        execute_cmd.assert_called_once_with(
            "fakeid", 'rm -f /etc/sysconfig/network/ifcfg-enc112')

    def test_zdirect_delete_network_configuration_ubuntu20(self):
        execute_cmd = self._zdirect_delete('ubuntu22.04', 'enc112')
        execute_cmd.assert_called_once_with(
            "fakeid", 'rm -f /etc/netplan/60-neth-enc112.yaml')

    def test_zdirect_delete_network_configuration_ubuntu16(self):
        execute_cmd = self._zdirect_delete('ubuntu16.04', 'enc112')
        execute_cmd.assert_called_once_with(
            "fakeid", 'rm -f /etc/network/interfaces.d/enc112')

    def test_zdirect_delete_network_configuration_rhcos(self):
        # nothing to remove in the guest, the pcif is still detached
        execute_cmd = self._zdirect_delete('rhcos4', 'enc112')
        execute_cmd.assert_not_called()

    @mock.patch('zvmsdk.smtclient.SMTClient.detach_pcif')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info',
                create=True)
    def test_zdirect_delete_network_configuration_guest_cmd_failed(
            self, intf_info, execute_cmd, detach_pcif):
        # the pcif must still be detached if the guest can not be cleaned
        intf_info.side_effect = exception.SDKInternalError(msg="fake")
        self.networkops.zdirect_delete_network_configuration(
            "fakeid", 'rhel9', '00000112', active=True)
        execute_cmd.assert_not_called()
        detach_pcif.assert_called_once_with("fakeid", '00000112',
                                            active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.detach_pcif')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info',
                create=True)
    def test_zdirect_delete_network_configuration_rm_failed(
            self, intf_info, execute_cmd, detach_pcif):
        intf_info.return_value = 'enc112'
        execute_cmd.side_effect = exception.SDKSMTRequestFailed(
            {'overallRC': 1}, "fake")
        self.networkops.zdirect_delete_network_configuration(
            "fakeid", 'rhel9', '00000112', active=True)
        detach_pcif.assert_called_once_with("fakeid", '00000112',
                                            active=True)

    @mock.patch('zvmsdk.smtclient.SMTClient.detach_pcif')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info',
                create=True)
    def test_zdirect_delete_network_configuration_inactive(
            self, intf_info, execute_cmd, detach_pcif):
        # no interface in the guest to clean when it is not active
        self.networkops.zdirect_delete_network_configuration(
            "fakeid", 'rhel9', '00000112', active=False)
        intf_info.assert_not_called()
        execute_cmd.assert_not_called()
        detach_pcif.assert_called_once_with("fakeid", '00000112',
                                            active=False)

    @mock.patch('zvmsdk.smtclient.SMTClient.detach_pcif')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info',
                create=True)
    def test_zdirect_delete_network_configuration_unknown_os(
            self, intf_info, execute_cmd, detach_pcif):
        # an unsupported os_version can not stop the pcif detach either
        self.networkops.zdirect_delete_network_configuration(
            "fakeid", 'unknownos1', '00000112', active=True)
        execute_cmd.assert_not_called()
        detach_pcif.assert_called_once_with("fakeid", '00000112',
                                            active=True)
