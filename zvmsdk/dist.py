#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2017,2022 IBM Corp.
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


import abc
import netaddr
import os
import shlex
import six
from jinja2 import Environment, FileSystemLoader

from zvmsdk import config
from zvmsdk import exception
from zvmsdk import log
from zvmsdk import smtclient


CONF = config.CONF
LOG = log.LOG


@six.add_metaclass(abc.ABCMeta)
class LinuxDist(object):
    """Linux distribution base class

    Due to we need to interact with linux dist and inject different files
    according to the dist version. Currently RHEL6, RHEL7, SLES11, SLES12
    , UBUNTU16 and RHCOS4 are supported.
    """
    def __init__(self):
        self._smtclient = smtclient.get_smtclient()

    def create_network_configuration_files(self, file_path, guest_networks,
                                           first, active=False):
        """Generate network configuration files for guest VM
        :param list guest_networks:  a list of network info for the guest.
               It has one dictionary that contain some of the below keys for
               each network, the format is:
               {'method': (str) NIC initialization method,
               'ip_addr': (str) IP address,
               'dns_addr': (list) DNS addresses,
               'gateway_addr': (str) gateway address,
               'cidr': (str) CIDR format
               'nic_vdev': (str) VDEV of the NIC}

               Example for guest_networks:
               [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000'},
               {'ip_addr': '192.168.96.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.96.1',
               'cidr': "192.168.96.0/24",
               'nic_vdev': '1003'},
               {'method': 'dhcp',
               'nic_vdev': '1004',
               'mac_addr': '02:00:00:ab:cd:ef'}
               ]
        :returns cfg_files: the network interface configuration file name
                            and file content
                 cmd_strings: shell command, helps to enable the network
                              interface, will be put into znetconfig file
                 clean_cmd: if first is true, it is used to erase the previous
                           network interface configuration, will be put into
                           invokeScript file
                 net_enable_cmd: 'ip addr' and 'ip link' command to enable the
                                 new network interface
        """
        cfg_files = []
        cmd_strings = ''
        udev_cfg_str = ''
        dns_cfg_str = ''
        route_cfg_str = ''
        net_enable_cmd = ''
        cmd_str = None
        file_path = self._get_network_file_path()
        file_name_route = file_path + 'routes'
        if first:
            clean_cmd = self._get_clean_command()
        else:
            clean_cmd = ''

        file_name_dns = self._get_dns_filename()
        for idx, network in enumerate(guest_networks):
            # Mark 1st network in guest_networks as primary
            network['primary'] = True if idx == 0 else False
            base_vdev = network['nic_vdev'].lower()
            file_name = self._get_device_filename(base_vdev)
            (cfg_str, cmd_str, dns_str,
                route_str, net_cmd) = self._generate_network_configuration(
                                                network,
                                                base_vdev, active=active)
            LOG.debug('Network configure file content is: %s', cfg_str)
            target_net_conf_file_name = file_path + file_name
            cfg_files.append((target_net_conf_file_name, cfg_str))
            udev_cfg_str += self._get_udev_configuration(base_vdev,
                                '0.0.' + str(base_vdev).zfill(4))
            self._append_udev_rules_file(cfg_files, base_vdev)
            if cmd_str is not None:
                cmd_strings += cmd_str
            if net_cmd is not None:
                net_enable_cmd += net_cmd
            if len(dns_str) > 0:
                dns_cfg_str += dns_str
            if len(route_str) > 0:
                route_cfg_str += route_str

        if len(dns_cfg_str) > 0:
            cfg_files.append((file_name_dns, dns_cfg_str))
        cmd_strings = self._append_udev_info(cmd_strings, cfg_files,
                                             file_name_route,
                                             route_cfg_str,
                                             udev_cfg_str, first)
        return cfg_files, cmd_strings, clean_cmd, net_enable_cmd

    def _generate_network_configuration(self, network, vdev, active=False):
        method = 'static'
        ip_v4 = dns_str = gateway_v4 = ''
        ip_cidr = netmask_v4 = broadcast_v4 = ''
        net_cmd = mtu = ''
        dns_v4 = []

        if (('method' in network.keys()) and
            (network['method'] is not None)):
            method = network['method']

        if (('ip_addr' in network.keys()) and
            (network['ip_addr'] is not None)):
            ip_v4 = network['ip_addr']

        if (('gateway_addr' in network.keys()) and
            (network['gateway_addr'] is not None) and network['primary']):
            gateway_v4 = network['gateway_addr']

        if (('dns_addr' in network.keys()) and
            (network['dns_addr'] is not None) and
            (len(network['dns_addr']) > 0)):
            for dns in network['dns_addr']:
                dns_str += 'nameserver ' + dns + '\n'
                dns_v4.append(dns)

        if (('cidr' in network.keys()) and
            (network['cidr'] is not None)):
            ip_cidr = network['cidr']
            netmask_v4 = str(netaddr.IPNetwork(ip_cidr).netmask)
            broadcast_v4 = str(netaddr.IPNetwork(ip_cidr).broadcast)
            if broadcast_v4 == 'None':
                broadcast_v4 = ''

        if (('mtu' in network.keys()) and
            (network['mtu'] is not None)):
            mtu = str(network['mtu'])

        device = self._get_device_name(vdev)
        address_read = str(vdev).zfill(4)
        address_write = str(hex(int(vdev, 16) + 1))[2:].zfill(4)
        address_data = str(hex(int(vdev, 16) + 2))[2:].zfill(4)
        subchannels = '0.0.%s' % address_read.lower()
        subchannels += ',0.0.%s' % address_write.lower()
        subchannels += ',0.0.%s' % address_data.lower()

        cfg_str = self._get_cfg_str(device, method, broadcast_v4, gateway_v4,
                                    ip_v4, netmask_v4, address_read,
                                    subchannels, dns_v4, mtu)
        cmd_str = self._get_cmd_str(address_read, address_write,
                                    address_data)
        route_str = self._get_route_str(method, gateway_v4)
        if active and ip_v4 != '':
            if ip_cidr != '':
                mask = ip_cidr.rpartition('/')[2]
            else:
                mask = '32'
            full_ip = '%s/%s' % (ip_v4, mask)
            net_cmd = self._enable_network_interface(device, full_ip,
                                                     broadcast_v4)

        return cfg_str, cmd_str, dns_str, route_str, net_cmd

    def get_simple_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -A',
                          'cio_ignore -u'))

    def get_device_name(self, vdev):
        return self._get_device_name(vdev)

    def get_network_configuration_files(self, vdev):
        vdev = vdev.lower()
        file_path = self._get_network_file_path()
        device = self._get_device_filename(vdev)
        target_net_conf_file_name = os.path.join(file_path, device)
        return target_net_conf_file_name

    def get_neth_configuration_file(self, intf_name):
        """Get the configuration file of a NETH (PCIF) network interface.

        Return an empty string if the distro has no such per-interface file.
        """
        return os.path.join(self._get_network_file_path(),
                            'ifcfg-%s' % intf_name)

    def delete_vdev_info(self, vdev):
        cmd = self._delete_vdev_info(vdev)
        return cmd

    @abc.abstractmethod
    def _get_network_file_path(self):
        """Get network file configuration path."""
        pass

    @abc.abstractmethod
    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        "generate punch script for attachment configuration"
        pass

    @abc.abstractmethod
    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        "generate punch script for detachment configuration"
        pass

    @abc.abstractmethod
    def _get_cfg_str(self, device, method, broadcast_v4, gateway_v4, ip_v4,
                     netmask_v4, address_read, subchannels):
        """construct configuration file of network device."""
        pass

    @abc.abstractmethod
    def _get_device_filename(self, vdev):
        """construct the name of a network device file."""
        pass

    @abc.abstractmethod
    def _get_route_str(self, method, gateway_v4):
        """construct a router string."""
        pass

    @abc.abstractmethod
    def _enable_network_interface(self, device, ip, broadcast):
        """construct a router string."""
        pass

    @abc.abstractmethod
    def _get_clean_command(self):
        """construct a clean command to remove."""
        pass

    @abc.abstractmethod
    def _get_cmd_str(self, address_read, address_write, address_data):
        """construct network startup command string."""
        pass

    @abc.abstractmethod
    def _get_dns_filename(self):
        """construct the name of dns file."""
        pass

    def _parse_neth_params(self, network):
        """Parse network dictionary for NETH interface configuration."""
        method = 'static'
        if network.get('method') is not None:
            method = network['method'].lower()

        ip = ''
        gateway = ''
        netmask = ''
        prefixlen = ''
        broadcast = ''
        if method == 'static':
            ip = network.get('ip_addr') or ''
            gateway = network.get('gateway_addr') or ''
            ip_cidr = network.get('cidr') or ''
            if ip_cidr:
                ip_net = netaddr.IPNetwork(ip_cidr)
                netmask = str(ip_net.netmask)
                prefixlen = str(ip_net.prefixlen)
                # no broadcast address for /31 and /32 networks
                if ip_net.broadcast is not None:
                    broadcast = str(ip_net.broadcast)

        mtu = ''
        if network.get('mtu') is not None:
            mtu = str(network['mtu'])

        dns = network.get('dns_addr') or []

        return {
            'method': method,
            'ip': ip,
            'gateway': gateway,
            'netmask': netmask,
            'prefixlen': prefixlen,
            'broadcast': broadcast,
            'mtu': mtu,
            'dns': dns,
        }

    @abc.abstractmethod
    def get_znetconfig_contents(self):
        """construct znetconfig file will be called during first boot."""
        pass

    @abc.abstractmethod
    def _get_device_name(self, vdev):
        """construct the name of a network device."""
        pass

    @abc.abstractmethod
    def _get_udev_configuration(self, device, dev_channel):
        """construct udev configuration info."""
        pass

    @abc.abstractmethod
    def _get_udev_rules(self, channel_read, channel_write, channel_data):
        """construct udev rules info."""
        pass

    @abc.abstractmethod
    def _append_udev_info(self, cmd_str, cfg_files, file_name_route,
                          route_cfg_str, udev_cfg_str, first=False):
        return cmd_str

    @abc.abstractmethod
    def _append_udev_rules_file(self, cfg_files, base_vdev):
        pass

    @abc.abstractmethod
    def get_scp_string(self, root, fcp, wwpn, lun):
        """construct scp_data string for ipl parameter"""
        pass

    @abc.abstractmethod
    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        """construct the lines composing the script to generate
           the /etc/zipl.conf file
        """
        pass

    @abc.abstractmethod
    def create_active_net_interf_cmd(self):
        """construct active command which will initialize and configure VM."""
        pass

    @abc.abstractmethod
    def _delete_vdev_info(self, vdev):
        """delete udev rules file."""
        pass

    def get_neth_file_cmd(self, filename):
        """Return shell commands to run before the NETH config file is written.

        Base implementation: nothing to prepare.
        """
        return ''

    def get_neth_route_files(self, network, intf_name):
        """Return [(filename, content)] of extra route files for a NETH nic.

        Base implementation: the default gateway is carried inside the
        interface configuration file, so no extra files are needed.
        """
        return []

    def get_neth_dns_cmd(self, dns):
        """Return shell commands to configure DNS for a NETH interface.

        Base implementation: no extra DNS configuration needed — DNS addresses
        are carried directly inside the ifcfg file (e.g. DNS1= on RHEL).
        Subclasses that use a different mechanism (e.g. SLES/wicked) override.
        """
        return ''

    def generate_set_hostname_script(self, hostname):
        lines = ['#!/bin/bash\n',
                 'echo -n %s > /etc/hostname\n' % hostname,
                 '/bin/hostname %s\n' % hostname]
        return lines

    def get_template(self, module, template_name):
        relative_path = module + "/templates"
        base_path = os.path.dirname(os.path.abspath(__file__))
        template_file_path = os.path.join(base_path, relative_path,
                                          template_name)
        template_file_directory = os.path.dirname(template_file_path)
        template_loader = FileSystemLoader(searchpath=template_file_directory)
        env = Environment(loader=template_loader)
        template = env.get_template(template_name)
        return template

    def get_extend_partition_cmds(self):
        template = self.get_template("vmactions", "grow_root_volume.j2")
        content = template.render()
        return content


class rhel(LinuxDist):
    def _get_network_file_path(self):
        return '/etc/sysconfig/network-scripts/'

    def _get_cfg_str(self, device, method, broadcast_v4, gateway_v4, ip_v4,
                     netmask_v4, address_read, subchannels, dns_v4, mtu):
        cfg_str = 'DEVICE=\"' + device + '\"\n'
        cfg_str += 'BOOTPROTO=\"' + method + '"\n'
        if method == 'static':
            cfg_str += 'BROADCAST=\"' + broadcast_v4 + '\"\n'
            cfg_str += 'GATEWAY=\"' + gateway_v4 + '\"\n'
            cfg_str += 'IPADDR=\"' + ip_v4 + '\"\n'
            cfg_str += 'NETMASK=\"' + netmask_v4 + '\"\n'
        cfg_str += 'NETTYPE=\"qeth\"\n'
        cfg_str += 'ONBOOT=\"yes\"\n'
        cfg_str += 'PORTNAME=\"PORT' + address_read + '\"\n'
        cfg_str += 'OPTIONS=\"layer2=1\"\n'
        cfg_str += 'SUBCHANNELS=\"' + subchannels + '\"\n'
        cfg_str += 'MTU=\"' + mtu + '\"\n'
        if (dns_v4 is not None) and (len(dns_v4) > 0):
            i = 1
            for dns in dns_v4:
                cfg_str += 'DNS' + str(i) + '=\"' + dns + '\"\n'
                i += 1
        return cfg_str

    def _get_route_str(self, method, gateway_v4):
        return ''

    def _get_cmd_str(self, address_read, address_write, address_data):
        return ''

    def _get_dns_filename(self):
        return '/etc/resolv.conf'

    def _get_device_name(self, vdev):
        return 'eth' + str(vdev).zfill(4)

    def _get_udev_configuration(self, device, dev_channel):
        return ''

    def _append_udev_info(self, cmd_str, cfg_files, file_name_route,
                          route_cfg_str, udev_cfg_str, first=False):
        return cmd_str

    def _get_udev_rules(self, channel_read, channel_write, channel_data):
        """construct udev rules info."""
        return ''

    def _append_udev_rules_file(self, cfg_files, base_vdev):
        pass

    def _enable_network_interface(self, device, ip, broadcast):
        return ''

    def _delete_vdev_info(self, vdev):
        return ''

    def get_neth_cfg(self, network, intf_name):
        """Return (filename, cfg_str) for a NETH ifcfg file (RHEL format)."""
        file_path = self._get_network_file_path()
        filename = "%sifcfg-%s" % (file_path, intf_name)
        params = self._parse_neth_params(network)

        cfg_str = 'DEVICE=\"' + intf_name + '\"\n'
        cfg_str += 'BOOTPROTO=\"' + params['method'] + '\"\n'
        if params['method'] == 'static':
            cfg_str += 'IPADDR=\"' + params['ip'] + '\"\n'
            cfg_str += 'NETMASK=\"' + params['netmask'] + '\"\n'
            if params['broadcast']:
                cfg_str += 'BROADCAST=\"' + params['broadcast'] + '\"\n'
            if params['gateway']:
                cfg_str += 'GATEWAY=\"' + params['gateway'] + '\"\n'
        cfg_str += 'ONBOOT=\"yes\"\n'
        if params['mtu']:
            cfg_str += 'MTU=\"' + params['mtu'] + '\"\n'
        if params['dns']:
            for i, dns in enumerate(params['dns'], start=1):
                cfg_str += 'DNS%d=\"%s\"\n' % (i, dns)
        return filename, cfg_str


class rhel6(rhel):
    def get_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          'service network restart',
                          'cio_ignore -u'))

    def _get_device_filename(self, vdev):
        return 'ifcfg-eth' + str(vdev).zfill(4)

    def _get_all_device_filename(self):
        return 'ifcfg-eth*'

    def _get_device_name(self, vdev):
        return 'eth' + str(vdev).zfill(4)

    def get_scp_string(self, root, fcp, wwpn, lun):
        return ("=root=%(root)s selinux=0 "
                "rd_ZFCP=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s") % {
                'root': root, 'fcp': fcp, 'wwpn': wwpn, 'lun': lun}

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        return ['#!/bin/bash\n',
                ('echo -e "[defaultboot]\\n'
                 'timeout=5\\n'
                 'default=boot-from-volume\\n'
                 'target=/boot/\\n'
                 '[boot-from-volume]\\n'
                 'image=%(image)s\\n'
                 'ramdisk=%(ramdisk)s\\n'
                 'parameters=\\"root=%(root)s '
                 'rd_ZFCP=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s selinux=0\\""'
                 '>/etc/zipl_volume.conf\n'
                 'zipl -c /etc/zipl_volume.conf')
                % {'image': image, 'ramdisk': ramdisk, 'root': root,
                   'fcp': fcp, 'wwpn': wwpn, 'lun': lun}]

    def create_active_net_interf_cmd(self):
        return 'service zvmguestconfigure start'

    def _get_clean_command(self):
        files = os.path.join(self._get_network_file_path(),
                             self._get_all_device_filename())
        return '\nrm -f %s\n' % files

    def generate_set_hostname_script(self, hostname):
        lines = ['#!/bin/bash\n',
                 'sed -i "s/^HOSTNAME=.*/HOSTNAME=%s/" '
                    '/etc/sysconfig/network\n' % hostname,
                 '/bin/hostname %s\n' % hostname]
        return lines

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        "generate punch script for attachment configuration"
        func_name = 'get_volume_attach_configuration_cmds'
        raise exception.SDKFunctionNotImplementError(func=func_name,
                                                     modID='volume')

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        "generate punch script for detachment configuration"
        func_name = 'get_volume_detach_configuration_cmds'
        raise exception.SDKFunctionNotImplementError(func=func_name,
                                                     modID='volume')


class rhel7(rhel):
    def get_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          'cio_ignore -u'))

    def _get_device_filename(self, vdev):
        # Construct a device like ifcfg-enccw0.0.1000, ifcfg-enccw0.0.1003
        return 'ifcfg-enccw0.0.' + str(vdev).zfill(4)

    def _get_all_device_filename(self):
        return 'ifcfg-enccw0.0.*'

    def _get_device_name(self, vdev):
        # Construct a device like enccw0.0.1000, enccw0.0.1003
        return 'enccw0.0.' + str(vdev).zfill(4)

    def get_scp_string(self, root, fcp, wwpn, lun):
        return ("=root=%(root)s selinux=0 zfcp.allow_lun_scan=0 "
                "rd.zfcp=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s") % {
                'root': root, 'fcp': fcp, 'wwpn': wwpn, 'lun': lun}

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        return ['#!/bin/bash\n',
                ('echo -e "[defaultboot]\\n'
                 'timeout=5\\n'
                 'default=boot-from-volume\\n'
                 'target=/boot/\\n'
                 '[boot-from-volume]\\n'
                 'image=%(image)s\\n'
                 'ramdisk=%(ramdisk)s\\n'
                 'parameters=\\"root=%(root)s '
                 'rd.zfcp=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s '
                 'zfcp.allow_lun_scan=0 selinux=0\\""'
                 '>/etc/zipl_volume.conf\n'
                 'zipl -c /etc/zipl_volume.conf')
                % {'image': image, 'ramdisk': ramdisk, 'root': root,
                   'fcp': fcp, 'wwpn': wwpn, 'lun': lun}]

    def _enable_network_interface(self, device, ip, broadcast):
        if len(broadcast) > 0:
            activeIP_str = 'ip addr add %s broadcast %s dev %s\n' % (ip,
                                                    broadcast, device)
        else:
            activeIP_str = 'ip addr add %s dev %s\n' % (ip, device)
        activeIP_str += 'ip link set dev %s up\n' % device
        return activeIP_str

    def create_active_net_interf_cmd(self):
        return 'systemctl start zvmguestconfigure.service'

    def _get_clean_command(self):
        files = os.path.join(self._get_network_file_path(),
                             self._get_all_device_filename())
        return '\nrm -f %s\n' % files

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        """rhel7"""
        template = self.get_template("volumeops", "rhel7_attach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename)
        return content

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        """rhel7"""
        if connections > 0:
            # if this volume is the last volume
            # we need to know it and offline the FCP devices
            is_last_volume = 0
        else:
            is_last_volume = 1
        template = self.get_template("volumeops", "rhel7_detach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename,
                                  is_last_volume=is_last_volume)
        return content


class rhel8(rhel7):
    """docstring for rhel8"""

    def _get_device_filename(self, vdev):
        return 'ifcfg-enc' + str(vdev).zfill(4)

    def _get_all_device_filename(self):
        return 'ifcfg-enc*'

    def _get_device_name(self, vdev):
        # Construct a device like enc1000
        return 'enc' + str(vdev).zfill(4)

    def _get_clean_command(self):
        files = os.path.join(self._get_network_file_path(),
                             self._get_all_device_filename())
        return '\nrm -f %s\n' % files

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        """rhel8 attach script generation"""
        template = self.get_template("volumeops", "rhel8_attach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename)
        return content

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        """rhel8 detach script generation"""
        if connections > 0:
            # if this volume is the last volume
            # we need to know it and offline the FCP devices
            is_last_volume = 0
        else:
            is_last_volume = 1
        template = self.get_template("volumeops", "rhel8_detach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename,
                                  is_last_volume=is_last_volume)
        return content


class rhel9(rhel8):
    """RHEL 9 and later: NETH is configured with a NetworkManager keyfile.

    ifcfg files are deprecated on RHEL 9 (the network-scripts directory is
    not even present by default) and are no longer read on RHEL 10.
    """

    _NM_KEYFILE_DIR = '/etc/NetworkManager/system-connections/'

    def get_neth_cfg(self, network, intf_name):
        """Return (filename, cfg_str) for a NETH NetworkManager keyfile."""
        filename = '%s%s.nmconnection' % (self._NM_KEYFILE_DIR, intf_name)
        params = self._parse_neth_params(network)

        cfg_str = '[connection]\n'
        cfg_str += 'id=%s\n' % intf_name
        cfg_str += 'type=ethernet\n'
        cfg_str += 'interface-name=%s\n' % intf_name
        cfg_str += 'autoconnect=true\n'

        if params['mtu']:
            cfg_str += '\n[ethernet]\n'
            cfg_str += 'mtu=%s\n' % params['mtu']

        cfg_str += '\n[ipv4]\n'
        if params['method'] == 'static':
            cfg_str += 'method=manual\n'
            if params['ip']:
                addr = params['ip']
                if params['prefixlen']:
                    addr += '/' + params['prefixlen']
                if params['gateway']:
                    addr += ',' + params['gateway']
                cfg_str += 'address1=%s\n' % addr
        else:
            cfg_str += 'method=auto\n'
        if params['dns']:
            cfg_str += 'dns=%s;\n' % ';'.join(params['dns'])
        return filename, cfg_str

    def get_neth_configuration_file(self, intf_name):
        return '%s%s.nmconnection' % (self._NM_KEYFILE_DIR, intf_name)

    def get_neth_file_cmd(self, filename):
        # NetworkManager ignores keyfiles that are accessible by group or
        # others. invokeScript.sh writes the file with 'cat >', which keeps
        # the mode of an existing file, so create it as 0600 first.
        return 'install -m 600 /dev/null %s\n' % shlex.quote(filename)


class rhel10(rhel9):
    pass


class rhcos(LinuxDist):
    def get_neth_configuration_file(self, intf_name):
        # CoreOS network is configured by kernel parameters, no file to remove
        return ''

    def create_coreos_parameter(self, network_info, userid=''):
        try:
            # TODO: fix the limitation that assuming the first NIC configured
            vif = network_info[0]
            ip_addr = vif['ip_addr']
            gateway_addr = vif['gateway_addr']
            netmask = vif['cidr'].split("/")[-1]
            nic_name = "enc" + vif.get('nic_vdev', CONF.zvm.default_nic_vdev)
            hostname = vif.get('hostname', userid) or "localhost"
            # update DNS name server info if they are defined in subnet
            _dns = ["", ""]
            if 'dns_addr' in vif.keys():
                if ((vif['dns_addr'] is not None) and
                    (len(vif['dns_addr']) > 0)):
                    _index = 0
                    for dns in vif['dns_addr']:
                        _dns[_index] = dns
                        _index += 1
            mtu = vif['mtu']
            # transfor network info and hostname into form of
            # ip=<client-IP>:[<peer>]:<gateway-IP>:<netmask>:<client_hostname>
            # :<interface>:none[:[<dns1>][:<dns2>]];<mtu>
            result = "%s::%s:%s:%s:%s:none:%s:%s;%s" % (ip_addr, gateway_addr,
                        netmask, hostname, nic_name, _dns[0], _dns[1], mtu)
            return result
        except Exception as err:
            LOG.error("Failed to create coreos parameter for userid '%s',"
                      "error: %s" % (userid, err))
            raise

    def create_coreos_parameter_temp_file(self, network_info, userid):
        # Create the coreos parameters for ZCC, includes ignitionUrl, diskType,
        # nicID and ipConfig, then save them in a temp file
        try:
            result = self.create_coreos_parameter(network_info, userid)
            tmp_path = self._smtclient.get_guest_path(userid.upper())
            LOG.debug("Created coreos fixed ip parameter: %(result)s, "
                      "writing them to tempfile: %(tmp_path)s/fixed_ip_param"
                      % {'result': result, 'tmp_path': tmp_path})
            with open('%s/fixed_ip_param' % tmp_path, 'w') as f:
                f.write(result)
                f.write('\n')
            return True
        except Exception as err:
            LOG.error("Failed to create coreos parameter for userid '%s',"
                      "error: %s" % (userid, err))
            return False

    def read_coreos_parameter(self, userid):
        # read coreos fixed ip parameters from tempfile by matching userid
        tmp_path = self._smtclient.get_guest_path(userid.upper())
        tmp_file_path = ('%s/fixed_ip_param' % tmp_path)
        with open(tmp_file_path, 'r') as f:
            fixed_ip_parameter = f.read().replace('\n', '')
            LOG.debug('Read coreos fixed ip parameter: %(parameter)s '
                      'from tempfile: %(filename)s'
                      % {'parameter': fixed_ip_parameter,
                      'filename': tmp_file_path})
        # Clean up tempfile
        self._smtclient.clean_temp_folder(tmp_path)
        return fixed_ip_parameter

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        "generate punch script for attachment configuration"
        func_name = 'get_volume_attach_configuration_cmds'
        raise exception.SDKFunctionNotImplementError(func=func_name,
                                                     modID='volume')

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        "generate punch script for detachment configuration"
        func_name = 'get_volume_detach_configuration_cmds'
        raise exception.SDKFunctionNotImplementError(func=func_name,
                                                     modID='volume')

    def _append_udev_info(self, cmd_str, cfg_files, file_name_route,
                      route_cfg_str, udev_cfg_str, first=False):
        pass

    def _append_udev_rules_file(self, cfg_files, base_vdev):
        pass

    def _delete_vdev_info(self, vdev):
        pass

    def _enable_network_interface(self, device, ip, broadcast):
        pass

    def _get_cfg_str(self, device, method, broadcast_v4, gateway_v4, ip_v4,
                     netmask_v4, address_read, subchannels):
        pass

    def _get_clean_command(self):
        pass

    def _get_cmd_str(self, address_read, address_write, address_data):
        pass

    def _get_device_filename(self, vdev):
        pass

    def _get_device_name(self, vdev):
        pass

    def _get_dns_filename(self):
        pass

    def _get_network_file_path(self):
        pass

    def _get_route_str(self, method, gateway_v4):
        pass

    def _get_udev_configuration(self, device, dev_channel):
        pass

    def _get_udev_rules(self, channel_read, channel_write, channel_data):
        pass

    def create_active_net_interf_cmd(self):
        pass

    def get_scp_string(self, root, fcp, wwpn, lun):
        pass

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        pass

    def get_znetconfig_contents(self):
        pass


class rhcos4(rhcos):
    pass


class sles(LinuxDist):
    def _get_network_file_path(self):
        return '/etc/sysconfig/network/'

    def _get_cfg_str(self, device, method, broadcast_v4, gateway_v4, ip_v4,
                     netmask_v4, address_read, subchannels, dns_v4, mtu):
        cfg_str = "BOOTPROTO=\'%s\'\n" % method
        if method == 'static':
            cfg_str += "IPADDR=\'%s\'\n" % ip_v4
            cfg_str += "NETMASK=\'%s\'\n" % netmask_v4
            cfg_str += "BROADCAST=\'%s\'\n" % broadcast_v4
        cfg_str += "STARTMODE=\'onboot\'\n"
        cfg_str += ("NAME=\'OSA Express Network card (%s)\'\n" %
                    address_read)
        cfg_str += "MTU=\'%s\'\n" % mtu
        if (dns_v4 is not None) and (len(dns_v4) > 0):
            self.dns_v4 = dns_v4
        else:
            self.dns_v4 = None
        return cfg_str

    def _get_route_str(self, method, gateway_v4):
        route_str = ''
        if method == 'static':
            route_str = 'default %s - -\n' % gateway_v4
        return route_str

    def _get_cmd_str(self, address_read, address_write, address_data):
        cmd_str = 'qeth_configure -l 0.0.%s ' % address_read.lower()
        cmd_str += '0.0.%(write)s 0.0.%(data)s 1\n' % {'write':
                address_write.lower(), 'data': address_data.lower()}
        cmd_str += ('echo "0.0.%(read)s,0.0.%(write)s,0.0.%(data)s #`date`"'
                    ' >>/boot/zipl/active_devices.txt\n' % {'read':
                    address_read.lower(), 'write': address_write.lower(),
                    'data': address_data.lower()})
        return cmd_str

    def _get_dns_filename(self):
        return '/etc/resolv.conf'

    def get_neth_cfg(self, network, intf_name):
        """Return (filename, cfg_str) for a NETH ifcfg file (SLES format)."""
        file_path = self._get_network_file_path()
        filename = "%sifcfg-%s" % (file_path, intf_name)
        params = self._parse_neth_params(network)

        cfg_str = "BOOTPROTO=\'%s\'\n" % params['method']
        if params['method'] == 'static':
            cfg_str += "IPADDR=\'%s\'\n" % params['ip']
            cfg_str += "NETMASK=\'%s\'\n" % params['netmask']
            if params['broadcast']:
                cfg_str += "BROADCAST=\'%s\'\n" % params['broadcast']
        cfg_str += "STARTMODE=\'onboot\'\n"
        if params['mtu']:
            cfg_str += "MTU=\'%s\'\n" % params['mtu']
        # DNS1=/DNS2= keys are ignored by wicked; DNS is configured
        # via NETCONFIG_DNS_STATIC_SERVERS — see get_neth_dns_cmd().
        # The default gateway is not set in the ifcfg file either; it goes
        # to ifroute-<intf> — see get_neth_route_files().
        return filename, cfg_str

    def get_neth_file_cmd(self, filename):
        # get_neth_route_files() writes nothing for DHCP or without a
        # gateway. Remove the ifroute-<intf> left by an earlier static
        # configuration, so that its old default route does not survive.
        # The new one, if any, is written after this command runs.
        route_file = os.path.join(
            os.path.dirname(filename),
            os.path.basename(filename).replace('ifcfg-', 'ifroute-', 1))
        return 'rm -f %s\n' % shlex.quote(route_file)

    def get_neth_route_files(self, network, intf_name):
        """Return the ifroute-<intf> file holding the default route (SLES)."""
        params = self._parse_neth_params(network)
        if params['method'] != 'static' or not params['gateway']:
            return []
        filename = "%sifroute-%s" % (self._get_network_file_path(), intf_name)
        return [(filename,
                 self._get_route_str(params['method'], params['gateway']))]

    def get_neth_dns_cmd(self, dns):
        """Return shell commands to configure DNS for a NETH interface on SLES.

        Wicked ignores DNS1=/DNS2= in ifcfg files; the authoritative mechanism
        is NETCONFIG_DNS_STATIC_SERVERS in /etc/sysconfig/network/config.
        We strip any existing value first, then append the new one so that
        repeated calls are idempotent.
        """
        if not dns:
            return ''
        replace_var = 'NETCONFIG_DNS_STATIC_SERVERS'
        replace_file = '/etc/sysconfig/network/config'
        for addr in dns:
            # the value is written into a root shell command on the guest
            if not netaddr.valid_ipv4(str(addr)):
                raise exception.SDKInvalidInputFormat(
                    msg='Invalid DNS IP address: %r' % (addr,))
        dns_addrs = ' '.join(dns)
        netconfig_dns = '%s="%s"' % (replace_var, dns_addrs)
        cmd = "sed -i '/^\\s*%s=\"/d' %s\n" % (replace_var, replace_file)
        cmd += "echo %s >> %s\n" % (shlex.quote(netconfig_dns), replace_file)
        return cmd

    def _get_device_filename(self, vdev):
        return 'ifcfg-eth' + str(vdev).zfill(4)

    def _get_all_device_filename(self):
        return 'ifcfg-eth*'

    def _get_device_name(self, vdev):
        return 'eth' + str(vdev).zfill(4)

    def _append_udev_info(self, cmd_str, cfg_files, file_name_route,
                          route_cfg_str, udev_cfg_str, first=False):
        udev_file_name = '/etc/udev/rules.d/70-persistent-net.rules'
        if first:
            cfg_files.append((udev_file_name, udev_cfg_str))
            if len(route_cfg_str) > 0:
                cfg_files.append((file_name_route, route_cfg_str))
        else:
            cmd_str += ("echo '%s'"
                        ' >>%s\n' % (udev_cfg_str, udev_file_name))
            if len(route_cfg_str) > 0:
                cmd_str += ('echo "%s"'
                        ' >>%s\n' % (route_cfg_str, file_name_route))
        return cmd_str

    def _get_udev_configuration(self, device, dev_channel):
        cfg_str = 'SUBSYSTEM==\"net\", ACTION==\"add\", DRIVERS==\"qeth\",'
        cfg_str += ' KERNELS==\"%s\", ATTR{type}==\"1\",' % dev_channel
        cfg_str += ' KERNEL==\"eth*\", NAME=\"eth%s\"\n' % device

        return cfg_str

    def _append_udev_rules_file(self, cfg_files, base_vdev):
        rules_file_name = '/etc/udev/rules.d/51-qeth-0.0.%s.rules' % base_vdev
        read_ch = '0.0.' + base_vdev
        write_ch = '0.0.' + str(hex(int(base_vdev, 16) + 1))[2:]
        data_ch = '0.0.' + str(hex(int(base_vdev, 16) + 2))[2:]
        udev_rules_str = self._get_udev_rules(read_ch, write_ch, data_ch)
        cfg_files.append((rules_file_name, udev_rules_str))

    def _get_udev_rules(self, channel_read, channel_write, channel_data):
        """construct udev rules info."""
        sub_str = '%(read)s %%k %(read)s %(write)s %(data)s qeth' % {
                                      'read': channel_read,
                                       'read': channel_read,
                                       'write': channel_write,
                                       'data': channel_data}
        rules_str = '# Configure qeth device at'
        rules_str += ' %(read)s/%(write)s/%(data)s\n' % {
                             'read': channel_read,
                             'write': channel_write,
                             'data': channel_data}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"drivers\", KERNEL=='
               '\"qeth\", IMPORT{program}=\"collect %s\"\n') % sub_str
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(read)s\", IMPORT{program}="collect %(channel)s\"\n') % {
                                 'read': channel_read, 'channel': sub_str}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(write)s\", IMPORT{program}=\"collect %(channel)s\"\n') % {
                            'write': channel_write, 'channel': sub_str}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(data)s\", IMPORT{program}=\"collect %(channel)s\"\n') % {
                                'data': channel_data, 'channel': sub_str}
        rules_str += ('ACTION==\"remove\", SUBSYSTEM==\"drivers\", KERNEL==\"'
           'qeth\", IMPORT{program}=\"collect --remove %s\"\n') % sub_str
        rules_str += ('ACTION==\"remove\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(read)s\", IMPORT{program}=\"collect --remove %(channel)s\"\n'
                   ) % {'read': channel_read, 'channel': sub_str}
        rules_str += ('ACTION==\"remove\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(write)s\", IMPORT{program}=\"collect --remove %(channel)s\"\n'
                   ) % {'write': channel_write, 'channel': sub_str}
        rules_str += ('ACTION==\"remove\", SUBSYSTEM==\"ccw\", KERNEL==\"'
           '%(data)s\", IMPORT{program}=\"collect --remove %(channel)s\"\n'
                   ) % {'data': channel_data, 'channel': sub_str}
        rules_str += ('TEST==\"[ccwgroup/%(read)s]\", GOTO=\"qeth-%(read)s'
           '-end\"\n') % {'read': channel_read, 'read': channel_read}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccw\", ENV{COLLECT_'
           '%(read)s}==\"0\", ATTR{[drivers/ccwgroup:qeth]group}=\"'
           '%(read)s,%(write)s,%(data)s\"\n') % {
                    'read': channel_read, 'read': channel_read,
                    'write': channel_write, 'data': channel_data}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"drivers\", KERNEL==\"qeth'
           '\", ENV{COLLECT_%(read)s}==\"0\", ATTR{[drivers/'
           'ccwgroup:qeth]group}=\"%(read)s,%(write)s,%(data)s\"\n'
           'LABEL=\"qeth-%(read)s-end\"\n') % {
            'read': channel_read, 'read': channel_read, 'write': channel_write,
            'data': channel_data, 'read': channel_read}
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccwgroup\", KERNEL=='
           '\"%s\", ATTR{layer2}=\"1\"\n') % channel_read
        rules_str += ('ACTION==\"add\", SUBSYSTEM==\"ccwgroup\", KERNEL=='
           '\"%s\", ATTR{online}=\"1\"\n') % channel_read
        return rules_str

    def get_scp_string(self, root, fcp, wwpn, lun):
        return ("=root=%(root)s "
                "zfcp.device=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s") % {
                'root': root, 'fcp': fcp, 'wwpn': wwpn, 'lun': lun}

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        return ['#!/bin/bash\n',
                ('echo -e "[defaultboot]\\n'
                 'default=boot-from-volume\\n'
                 '[boot-from-volume]\\n'
                 'image=%(image)s\\n'
                 'target = /boot/zipl\\n'
                 'ramdisk=%(ramdisk)s\\n'
                 'parameters=\\"root=%(root)s '
                 'zfcp.device=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s\\""'
                 '>/etc/zipl_volume.conf\n'
                 'mkinitrd\n'
                 'zipl -c /etc/zipl_volume.conf')
                % {'image': image, 'ramdisk': ramdisk, 'root': root,
                   'fcp': fcp, 'wwpn': wwpn, 'lun': lun}]

    def _enable_network_interface(self, device, ip, broadcast):
        return ''

    def _get_clean_command(self):
        files = os.path.join(self._get_network_file_path(),
                             self._get_all_device_filename())
        cmd = '\nrm -f %s\n' % files
        all_udev_rules_files = '/etc/udev/rules.d/51-qeth-0.0.*'
        cmd += 'rm -f %s\n' % all_udev_rules_files
        cmd += '> /boot/zipl/active_devices.txt\n'
        return cmd

    def _delete_vdev_info(self, vdev):
        """handle udev rules file."""
        vdev = vdev.lower()
        rules_file_name = '/etc/udev/rules.d/51-qeth-0.0.%s.rules' % vdev
        cmd = 'rm -f %s\n' % rules_file_name

        address = '0.0.%s' % str(vdev).zfill(4)
        udev_file_name = '/etc/udev/rules.d/70-persistent-net.rules'
        cmd += "sed -i '/%s/d' %s\n" % (address, udev_file_name)
        cmd += "sed -i '/%s/d' %s\n" % (address,
                                        '/boot/zipl/active_devices.txt')
        return cmd

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        """sles attach script generation"""
        template = self.get_template("volumeops", "sles_attach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        # TODO(bill): also consider is first attach or not
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename)
        return content

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        """sles detach script generation"""
        if connections > 0:
            # if this volume is the last volume
            # we need to know it and offline the FCP devices
            is_last_volume = 0
        else:
            is_last_volume = 1
        template = self.get_template("volumeops", "sles_detach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  target_filename=target_filename,
                                  is_last_volume=is_last_volume)
        return content


class sles11(sles):
    def get_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'sleep 2',
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          'service network restart',
                          'cio_ignore -u'))

    def create_active_net_interf_cmd(self):
        return 'service zvmguestconfigure start'


class sles12(sles):
    def get_znetconfig_contents(self):
        remove_route = 'rm -f %s/ifroute-eth*' % self._get_network_file_path()
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'sleep 2',
                          remove_route,
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          'cio_ignore -u',
                          'wicked ifreload all'))

    def get_scp_string(self, root, fcp, wwpn, lun):
        return ("=root=%(root)s zfcp.allow_lun_scan=0 "
                "zfcp.device=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s") % {
                'root': root, 'fcp': fcp, 'wwpn': wwpn, 'lun': lun}

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        return ['#!/bin/bash\n',
                ('echo -e "[defaultboot]\\n'
                 'default=boot-from-volume\\n'
                 '[boot-from-volume]\\n'
                 'image=%(image)s\\n'
                 'target = /boot/zipl\\n'
                 'ramdisk=%(ramdisk)s\\n'
                 'parameters=\\"root=%(root)s '
                 'zfcp.device=0.0.%(fcp)s,0x%(wwpn)s,0x%(lun)s '
                 'zfcp.allow_lun_scan=0\\""'
                 '>/etc/zipl_volume.conf\n'
                 'mkinitrd\n'
                 'zipl -c /etc/zipl_volume.conf')
                % {'image': image, 'ramdisk': ramdisk, 'root': root,
                   'fcp': fcp, 'wwpn': wwpn, 'lun': lun}]

    def create_active_net_interf_cmd(self):
        return 'systemctl start zvmguestconfigure.service'

    def _enable_network_interface(self, device, ip, broadcast):
        if len(broadcast) > 0:
            activeIP_str = 'ip addr add %s broadcast %s dev %s\n' % (ip,
                                                    broadcast, device)
        else:
            activeIP_str = 'ip addr add %s dev %s\n' % (ip, device)
        activeIP_str += 'ip link set dev %s up\n' % device
        return activeIP_str


class sles15(sles12):
    """docstring for sles15"""
    def get_znetconfig_contents(self):
        remove_route = 'rm -f %s/ifroute-eth*' % self._get_network_file_path()
        replace_var = 'NETCONFIG_DNS_STATIC_SERVERS'
        replace_file = '/etc/sysconfig/network/config'
        remove_dns_cfg = "sed -i '/^\s*%s=\"/d' %s" % (replace_var,
                replace_file)

        if self.dns_v4:
            dns_addrs = ' '.join(self.dns_v4)
            netconfig_dns = '%s="%s"' % (replace_var, dns_addrs)
            set_dns = "echo '%s' >> %s" % (netconfig_dns, replace_file)

            return '\n'.join(('cio_ignore -R',
                              'znetconf -R -n',
                              'sleep 2',
                              remove_route,
                              remove_dns_cfg,
                              set_dns,
                              'udevadm trigger',
                              'udevadm settle',
                              'sleep 2',
                              'znetconf -A',
                              'cio_ignore -u',
                              'wicked ifreload all'))
        else:
            return '\n'.join(('cio_ignore -R',
                              'znetconf -R -n',
                              'sleep 2',
                              remove_route,
                              remove_dns_cfg,
                              'udevadm trigger',
                              'udevadm settle',
                              'sleep 2',
                              'znetconf -A',
                              'cio_ignore -u',
                              'wicked ifreload all'))


class ubuntu(LinuxDist):
    def create_network_configuration_files(self, file_path, guest_networks,
                                           first, active=False):
        """Generate network configuration files for guest VM
        :param list guest_networks:  a list of network info for the guest.
               It has one dictionary that contain some of the below keys for
               each network, the format is:
               {'method': (str) NIC initialization method,
               'ip_addr': (str) IP address,
               'dns_addr': (list) DNS addresses,
               'gateway_addr': (str) gateway address,
               'cidr': (str) CIDR format
               'nic_vdev': (str) VDEV of the NIC}

               Example for guest_networks:
               [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000'},
               {'ip_addr': '192.168.96.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.96.1',
               'cidr': "192.168.96.0/24",
               'nic_vdev': '1003'},
               {'method': 'dhcp',
               'nic_vdev': '1004',
               'mac_addr': '02:00:00:ab:cd:ef'}
               ]
        """
        cfg_files = []
        cmd_strings = ''
        network_config_file_name = self._get_network_file()
        network_cfg_str = 'auto lo\n'
        network_cfg_str += 'iface lo inet loopback\n'
        net_enable_cmd = ''
        if first:
            clean_cmd = self._get_clean_command()
        else:
            clean_cmd = ''
            network_cfg_str = ''

        for idx, network in enumerate(guest_networks):
            # Mark 1st network in guest_networks as primary
            network['primary'] = True if idx == 0 else False
            base_vdev = network['nic_vdev'].lower()
            network_hw_config_fname = self._get_device_filename(base_vdev)
            network_hw_config_str = self._get_network_hw_config_str(base_vdev)
            cfg_files.append((network_hw_config_fname, network_hw_config_str))
            (cfg_str, dns_str) = self._generate_network_configuration(network,
                                    base_vdev)
            LOG.debug('Network configure file content is: %s', cfg_str)
            network_cfg_str += cfg_str
            if len(dns_str) > 0:
                network_cfg_str += dns_str
        if first:
            cfg_files.append((network_config_file_name, network_cfg_str))
        else:
            cmd_strings = ('echo "%s" >>%s\n' % (network_cfg_str,
                                                 network_config_file_name))
        return cfg_files, cmd_strings, clean_cmd, net_enable_cmd

    def get_network_configuration_files(self, vdev):
        vdev = vdev.lower()
        network_hw_config_fname = self._get_device_filename(vdev)
        return network_hw_config_fname

    def get_neth_configuration_file(self, intf_name):
        return '/etc/network/interfaces.d/%s' % intf_name

    def delete_vdev_info(self, vdev):
        cmd = self._delete_vdev_info(vdev)
        return cmd

    def _delete_vdev_info(self, vdev):
        """handle vdev related info."""
        vdev = vdev.lower()
        network_config_file_name = self._get_network_file()
        device = self._get_device_name(vdev)
        cmd = '\n'.join(("num=$(sed -n '/auto %s/=' %s)" % (device,
                                                    network_config_file_name),
                        "dns=$(awk 'NR==(\"\'$num\'\"+6)&&"
                        "/dns-nameservers/' %s)" %
                                                    network_config_file_name,
                        "if [[ -n $dns ]]; then",
                        "  sed -i '/auto %s/,+6d' %s" % (device,
                                                    network_config_file_name),
                        "else",
                        "  sed -i '/auto %s/,+5d' %s" % (device,
                                                    network_config_file_name),
                        "fi"))
        return cmd

    def get_neth_cfg(self, network, intf_name):
        """Return (filename, cfg_str) for a NETH config file (Ubuntu16 /etc/network/interfaces format)."""
        filename = '/etc/network/interfaces.d/' + intf_name
        params = self._parse_neth_params(network)

        cfg_str = 'auto ' + intf_name + '\n'
        cfg_str += 'iface ' + intf_name + ' inet ' + params['method'] + '\n'
        if params['method'] == 'static':
            cfg_str += 'address ' + params['ip'] + '\n'
            cfg_str += 'netmask ' + params['netmask'] + '\n'
            if params['broadcast']:
                cfg_str += 'broadcast ' + params['broadcast'] + '\n'
            if params['gateway']:
                cfg_str += 'gateway ' + params['gateway'] + '\n'
        if params['mtu']:
            cfg_str += 'mtu ' + params['mtu'] + '\n'
        if params['dns']:
            cfg_str += 'dns-nameservers ' + ' '.join(params['dns']) + '\n'
        return filename, cfg_str

    def _get_network_file(self):
        return '/etc/network/interfaces'

    def _get_cfg_str(self, device, method, broadcast_v4, gateway_v4, ip_v4,
                     netmask_v4, mtu):
        cfg_str = 'auto ' + device + '\n'
        cfg_str += 'iface ' + device + ' inet ' + method + '\n'
        if method == 'static':
            cfg_str += 'address ' + ip_v4 + '\n'
            cfg_str += 'netmask ' + netmask_v4 + '\n'
            cfg_str += 'broadcast ' + broadcast_v4 + '\n'
            cfg_str += 'gateway ' + gateway_v4 + '\n'
        if mtu:
            cfg_str += 'mtu ' + mtu + '\n'
        return cfg_str

    def _generate_network_configuration(self, network, vdev):
        method = 'static'
        ip_v4 = dns_str = gateway_v4 = ''
        netmask_v4 = broadcast_v4 = ''
        if (('method' in network.keys()) and
            (network['method'] is not None)):
            method = network['method']

        if (('ip_addr' in network.keys()) and
            (network['ip_addr'] is not None)):
            ip_v4 = network['ip_addr']

        if (('gateway_addr' in network.keys()) and
            (network['gateway_addr'] is not None) and network['primary']):
            gateway_v4 = network['gateway_addr']

        if (('dns_addr' in network.keys()) and
            (network['dns_addr'] is not None) and
            (len(network['dns_addr']) > 0)):
            for dns in network['dns_addr']:
                dns_str += 'dns-nameservers ' + dns + '\n'

        if (('cidr' in network.keys()) and
            (network['cidr'] is not None)):
            ip_cidr = network['cidr']
            netmask_v4 = str(netaddr.IPNetwork(ip_cidr).netmask)
            broadcast_v4 = str(netaddr.IPNetwork(ip_cidr).broadcast)
            if broadcast_v4 == 'None':
                broadcast_v4 = ''

        if (('mtu' in network.keys()) and
            (network['mtu'] is not None)):
            mtu = str(network['mtu'])

        device = self._get_device_name(vdev)
        cfg_str = self._get_cfg_str(device, method, broadcast_v4, gateway_v4,
                                    ip_v4, netmask_v4, mtu)

        return cfg_str, dns_str

    def _get_route_str(self, method, gateway_v4):
        return ''

    def _get_cmd_str(self, address_read, address_write, address_data):
        return ''

    def _enable_network_interface(self, device, ip):
        return ''

    def _get_device_name(self, device_num):
        return 'enc' + str(device_num)

    def _get_dns_filename(self):
        return ''

    def _get_device_filename(self, device_num):
        return '/etc/sysconfig/hardware/config-ccw-0.0.' + str(device_num)

    def _get_network_hw_config_str(self, base_vdev):
        ccwgroup_chans_str = ' '.join((
                            '0.0.' + str(hex(int(base_vdev, 16)))[2:],
                            '0.0.' + str(hex(int(base_vdev, 16) + 1))[2:],
                            '0.0.' + str(hex(int(base_vdev, 16) + 2))[2:]))
        return '\n'.join(('CCWGROUP_CHANS=(' + ccwgroup_chans_str + ')',
                          'QETH_OPTIONS=layer2'))

    def _get_network_file_path(self):
        pass

    def get_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'sleep 2',
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          '/etc/init.d/networking restart',
                          'cio_ignore -u'))

    def _get_udev_configuration(self, device, dev_channel):
        return ''

    def _append_udev_info(self, cmd_str, cfg_files, file_name_route,
                          route_cfg_str, udev_cfg_str, first=False):
        return cmd_str

    def get_scp_string(self, root, fcp, wwpn, lun):
        pass

    def get_zipl_script_lines(self, image, ramdisk, root, fcp, wwpn, lun):
        pass

    def _get_udev_rules(self, channel_read, channel_write, channel_data):
        """construct udev rules info."""
        return ''

    def _append_udev_rules_file(self, cfg_files, base_vdev):
        pass

    def create_active_net_interf_cmd(self):
        return "systemctl start zvmguestconfigure.service"

    def _get_clean_command(self):
        files = self._get_device_filename('*')
        cmd = '\nrm -f %s\n' % files
        return cmd

    def _check_multipath_tools(self):
        multipath = 'multipath'
        return multipath

    def _format_lun(self, lun):
        """ubuntu"""
        target_lun = int(lun[2:6], 16)
        return target_lun

    def get_volume_attach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point):
        """ubuntu attach script generation"""
        template = self.get_template("volumeops", "ubuntu_attach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        # the parameter 'target_lun' is hex for either v7k or ds8k:
        # for v7k, target_lun[2] == '0' and target_lun[6:] == '0'
        # for ds8k, target_lun[2] == '4'

        # in the future, we add support to other storage provider whose lun
        # id may use bits in target_lun[6:], such as, 0x0003040200000000

        # when attach v7k volume:
        #   1. if the lun id less than 256,
        #   the file under /dev/disk/by-path/ will as below,
        #   take 'lun id = 0' as example:
        #   ccw-0.0.5c03-fc-0x5005076802400c1a-lun-0,the the lun id is decimal.
        #   2. if the lun id is equal or more than 256,
        #   the file under /dev/disk/by-path/ will as below,
        #   take 'lun id = 256' as example:
        #   ccw-0.0.1a0d-fc-0x500507680b26bac7-lun-0x0100000000000000,
        #   the lun id is hex.
        # when attach ds8k volume:
        #   the file under /dev/disk/by-path/ will as below,
        #   take "volume id 140c" as example:
        #   ccw-0.0.1a0d-fc-0x5005076306035388-lun-0x4014400c00000000,
        #   the lun id is always hex.
        lun = self._format_lun(target_lun)
        if all([x == '0' for x in target_lun[6:]]) and lun < 256:
            lun_id = lun
        else:
            lun_id = target_lun
        # TODO(bill): also consider is first attach or not
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  lun_id=lun_id,
                                  target_filename=target_filename)
        return content

    def get_volume_detach_configuration_cmds(self, fcp_list, target_wwpns,
                                             target_lun, multipath,
                                             mount_point, connections):
        """ubuntu detach script generation"""
        if connections > 0:
            # if this volume is the last volume
            # we need to know it and offline the FCP devices
            is_last_volume = 0
        else:
            is_last_volume = 1
        template = self.get_template("volumeops", "ubuntu_detach_volume.j2")
        target_filename = mount_point.replace('/dev/', '')
        lun = self._format_lun(target_lun)
        if all([x == '0' for x in target_lun[6:]]) and lun < 256:
            lun_id = lun
        else:
            lun_id = target_lun
        content = template.render(fcp_list=fcp_list,
                                  wwpns=target_wwpns,
                                  lun=target_lun,
                                  lun_id=lun_id,
                                  target_filename=target_filename,
                                  is_last_volume=is_last_volume)
        return content


class ubuntu16(ubuntu):
    pass


class ubuntu20(ubuntu):
    def get_neth_configuration_file(self, intf_name):
        return '/etc/netplan/60-neth-%s.yaml' % intf_name

    def _get_device_filename(self, device_num):
        return '/etc/netplan/' + str(device_num) + '.yaml'

    def _get_network_file(self):
        return '/etc/netplan/00-zvmguestconfigure-config.yaml'

    def _get_network_file_path(self):
        return '/etc/netplan/'

    def get_znetconfig_contents(self):
        return '\n'.join(('cio_ignore -R',
                          'znetconf -R -n',
                          'sleep 2',
                          'udevadm trigger',
                          'udevadm settle',
                          'sleep 2',
                          'znetconf -A',
                          'netplan apply',
                          'cio_ignore -u'))

    def create_network_configuration_files(self, file_path, guest_networks,
                                           first, active=False):
        """Generate network configuration files for guest VM
        :param list guest_networks:  a list of network info for the guest.
               It has one dictionary that contain some of the below keys for
               each network, the format is:
               {'method': (str) NIC initialization method,
               'ip_addr': (str) IP address,
               'dns_addr': (list) DNS addresses,
               'gateway_addr': (str) gateway address,
               'cidr': (str) CIDR format
               'nic_vdev': (str) VDEV of the NIC}

               Example for guest_networks:
               [{'ip_addr': '192.168.95.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.95.1',
               'cidr': "192.168.95.0/24",
               'nic_vdev': '1000'},
               {'ip_addr': '192.168.96.10',
               'dns_addr': ['9.0.2.1', '9.0.3.1'],
               'gateway_addr': '192.168.96.1',
               'cidr': "192.168.96.0/24",
               'nic_vdev': '1003'},
               {'method': 'dhcp'
               'nic_vdev': '1004',
               'mac_addr': '02:00:00:ab:cd:ef'}
               ]
        """
        cfg_files = []
        cmd_strings = ''
        network_config_file_name = self._get_network_file()
        net_enable_cmd = ''
        if first:
            clean_cmd = self._get_clean_command()
        else:
            clean_cmd = ''

        device_cfg = {}
        for idx, network in enumerate(guest_networks):
            # Mark 1st network in guest_networks as primary
            network['primary'] = True if idx == 0 else False

            base_vdev = network['nic_vdev'].lower()
            device = self._get_device_name(base_vdev)

            device_cfg_str = self._generate_network_configuration(network,
                                    base_vdev)
            device_cfg[device] = device_cfg_str
        # For Ubuntu20 and Ubuntu 22, when there are multi NICs,
        # there is still 1 network config yml file, all NICs are
        # written in this file, example is:
        #  network:
        #   ethernets:
        #    enc1000:
        #     addresses:
        #     - 172.26.54.179/17
        #     gateway4: 172.26.0.1
        #     mtu: '1500'
        #    enc1003:
        #     addresses:
        #     - 192.168.6.5/24
        #     gateway4: '192.168.6.1'
        #     mtu: '1500'
        #  version: 2
        cfg_str = {'network':
                    {'version': 2,
                     'ethernets': device_cfg
                    }
                  }
        LOG.debug('Network configure file content is: %s', cfg_str)

        if first:
            cfg_files.append((network_config_file_name, cfg_str))
        else:
            # TODO: create interface with cmd_strings after VM deployed
            raise Exception('Ubuntu20 is not supported to create interface'
                            'after VM deployed.')

        return cfg_files, cmd_strings, clean_cmd, net_enable_cmd

    def _generate_network_configuration(self, network, vdev):
        ip_v4 = dns_str = gateway_v4 = ''
        cidr = mtu = ''
        dns_v4 = []
        if (('ip_addr' in network.keys()) and
            (network['ip_addr'] is not None)):
            ip_v4 = network['ip_addr']

        if (('gateway_addr' in network.keys()) and
            (network['gateway_addr'] is not None)):
            gateway_v4 = network['gateway_addr']

        if (('dns_addr' in network.keys()) and
            (network['dns_addr'] is not None) and
            (len(network['dns_addr']) > 0)):
            for dns in network['dns_addr']:
                dns_str += 'nameserver ' + dns + '\n'
                dns_v4.append(dns)

        if (('cidr' in network.keys()) and
            (network['cidr'] is not None)):
            cidr = network['cidr'].split('/')[1]

        if (('mtu' in network.keys()) and
            (network['mtu'] is not None)):
            mtu = str(network['mtu'])

        if dns_v4:
            cfg_str = {'addresses': [ip_v4 + '/' + cidr],
                       'gateway4': gateway_v4,
                       'mtu': mtu,
                       'nameservers':
                           {'addresses': dns_v4}
                       }
        else:
            cfg_str = {'addresses': [ip_v4 + '/' + cidr],
                        'gateway4': gateway_v4,
                        'mtu': mtu
                       }
        return cfg_str

    def get_neth_cfg(self, network, intf_name):
        """Return (filename, cfg_dict) for a NETH config file (Ubuntu20+ Netplan YAML format)."""
        filename = '/etc/netplan/60-neth-%s.yaml' % intf_name
        params = self._parse_neth_params(network)
        if params['method'] == 'dhcp':
            device_cfg = {'dhcp4': True}
        else:
            if params['ip']:
                if params['prefixlen']:
                    addr_str = '%s/%s' % (params['ip'], params['prefixlen'])
                else:
                    addr_str = params['ip']
                addresses = [addr_str]
            else:
                addresses = []
            device_cfg = {
                'addresses': addresses,
            }
            if params['gateway']:
                # 'gateway4' is deprecated in newer netplan releases
                device_cfg['routes'] = [{'to': '0.0.0.0/0',
                                         'via': params['gateway']}]
        if params['mtu']:
            device_cfg['mtu'] = int(params['mtu'])
        if params['dns']:
            device_cfg['nameservers'] = {'addresses': params['dns']}
        cfg_dict = {'network': {'version': 2, 'ethernets': {intf_name: device_cfg}}}
        return filename, cfg_dict

    def get_neth_file_cmd(self, filename):
        # Recent netplan warns about config files readable by others.
        # invokeScript.sh writes the file with 'cat >', which keeps the mode
        # of an existing file, so create it as 0600 first.
        return 'install -m 600 /dev/null %s\n' % shlex.quote(filename)


class ubuntu22(ubuntu20):
    pass


class ubuntu24(ubuntu20):
    pass


class ubuntu25(ubuntu20):
    pass


class LinuxDistManager(object):
    def get_linux_dist(self, os_version):
        distro, release = self.parse_dist(os_version)
        return globals()[distro + release]

    def _parse_release(self, os_version, distro, remain):
        supported = {'rhel': ['6', '7', '8', '9', '10'],
                     'sles': ['11', '12', '15'],
                     'ubuntu': ['16', '20', '22', '24', '25'],
                     'rhcos': ['4']}
        releases = supported[distro]

        for r in releases:
            if remain.startswith(r):
                return r
        else:
            msg = 'Can not handle os: %s' % os_version
            raise exception.ZVMException(msg=msg)

    def parse_dist(self, os_version):
        """Separate os and version from os_version.

        Possible return value are only:
        ('rhel', x.y) and ('sles', x.y) where x.y may not be digits
        """
        supported = {'rhel': ['rhel', 'redhat', 'red hat'],
                    'sles': ['suse', 'sles'],
                    'ubuntu': ['ubuntu'],
                    'rhcos': ['rhcos', 'coreos', 'red hat coreos']}
        os_version = os_version.lower()
        for distro, patterns in supported.items():
            for i in patterns:
                if os_version.startswith(i):
                    # Not guarrentee the version is digital
                    remain = os_version.split(i, 2)[1]
                    release = self._parse_release(os_version, distro, remain)
                    return distro, release

        msg = 'Can not handle os: %s' % os_version
        raise exception.ZVMException(msg=msg)
