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
import mock
import six

from zvmsdk import api
from zvmsdk import exception
from zvmsdk.tests.unit import base
from zvmsdk import vmops


class SDKAPITestCase(base.SDKTestCase):
    """Testcases for compute APIs."""

    @classmethod
    def setUpClass(cls):
        super(SDKAPITestCase, cls).setUpClass()
        cls.userid = 'TESTUID'
        cls.userid_list = ["USERID1", "USERID2"]

    def setUp(self):
        super(SDKAPITestCase, self).setUp()
        vmops.VMOps.check_guests_exist_in_db = mock.MagicMock()
        patcher = mock.patch('zvmsdk.volumeop.FCPManager.sync_db')
        self.addCleanup(patcher.stop)
        self.mock_sync_db = patcher.start()
        patcher_pchids = mock.patch("zvmsdk.utils.print_all_pchids", mock.Mock())
        patcher_pchids.start()
        self.addCleanup(patcher_pchids.stop)
        self.api = api.SDKAPI()

    def test_init_ComputeAPI(self):
        self.assertTrue(isinstance(self.api, api.SDKAPI))

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.edit_fcp_template")
    def test_edit_fcp_template(self, mock_edit_tmpl):
        """ Test edit_fcp_template """
        tmpl_id = 'fake_id'
        kwargs = {
            'name': 'new_name',
            'description': 'new_desc',
            'fcp_devices': '1A00-1A03;1B00-1B03',
            'host_default': False,
            'default_sp_list': ['sp1'],
            'min_fcp_paths_count': 2}
        self.api.edit_fcp_template(tmpl_id, **kwargs)
        mock_edit_tmpl.assert_called_once_with(tmpl_id, **kwargs)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.get_fcp_templates")
    def test_get_fcp_templates(self, mock_get_tmpl):
        """ Test get_fcp_templates """
        tmpl_list = ['fake_id']
        assigner_id = 'fake_user'
        host_default = True
        default_sp_list = ['fake_sp']
        self.api.get_fcp_templates(template_id_list=tmpl_list,
                                   assigner_id=assigner_id,
                                   default_sp_list=default_sp_list,
                                   host_default=host_default)
        mock_get_tmpl.assert_called_once_with(template_id_list=tmpl_list,
                                              assigner_id=assigner_id,
                                              default_sp_list=default_sp_list,
                                              host_default=host_default)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.get_fcp_templates_details")
    def test_get_fcp_templates_details(self, mock_get_tmpl_details):
        """ Test get_fcp_templates_details """
        tmpl_list = ['fake_id']
        self.api.get_fcp_templates_details(template_id_list=tmpl_list,
                                           raw=True, statistics=True,
                                           sync_with_zvm=False)
        mock_get_tmpl_details.assert_called_once_with(template_id_list=['fake_id'],
                                                      raw=True,
                                                      statistics=True,
                                                      sync_with_zvm=False)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.delete_fcp_template")
    def test_delete_fcp_template(self, mock_del_tmpl):
        self.api.delete_fcp_template('fake_id')
        mock_del_tmpl.assert_called_once_with('fake_id')

    @mock.patch("zvmsdk.vmops.VMOps.get_power_state")
    def test_guest_get_power_state_real(self, gstate):
        self.api.guest_get_power_state_real(self.userid)
        gstate.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.get_power_state")
    def test_guest_get_power_state(self, gstate, chk_uid):
        chk_uid.return_value = True
        self.api.guest_get_power_state(self.userid)
        chk_uid.assert_called_once_with(self.userid)
        gstate.assert_called_once_with(self.userid)

        chk_uid.reset_mock()
        gstate.reset_mock()
        chk_uid.return_value = False
        self.assertRaises(exception.SDKObjectNotExistError,
                          self.api.guest_get_power_state, self.userid)
        chk_uid.assert_called_once_with(self.userid)
        gstate.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.get_info")
    def test_guest_get_info(self, ginfo):
        self.api.guest_get_info(self.userid)
        ginfo.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.get_definition_info")
    def test_guest_get_user_direct_(self, ginfo):
        ginfo.return_value = {'user_direct':
                              ['CPU 00 BASE',
                               'USER USERID1 PASSWORD 4096m ']}
        expected_value = {'user_direct':
                          ['CPU 00 BASE',
                           'USER USERID1 ****** 4096m ']}
        result = self.api.guest_get_user_direct(self.userid)
        ginfo.assert_called_once_with(self.userid)
        self.assertEqual(result, expected_value)

    @mock.patch("zvmsdk.vmops.VMOps.get_adapters_info")
    def test_guest_get_adapters_info(self, adapters_info):
        self.api.guest_get_adapters_info(self.userid)
        adapters_info.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.guest_deploy")
    def test_guest_deploy(self, guest_deploy):
        user_id = 'fakevm'
        image_name = 'fakeimg'
        transportfiles = '/tmp/transport.tgz'
        vdev = '0100'
        self.api.guest_deploy(user_id, image_name,
                              transportfiles=transportfiles,
                              vdev=vdev)
        guest_deploy.assert_called_with(user_id.upper(), image_name,
                                        transportfiles, None, vdev,
                                        None, False)

    @mock.patch("zvmsdk.imageops.ImageOps.image_import")
    def test_image_import(self, image_import):
        image_name = '95a4da37-9f9b-4fb2-841f-f0bb441b7544'
        url = "file:///install/temp/test.img"
        image_meta = {'os_version': "rhel8.9"}
        self.api.image_import(image_name, url, image_meta)
        image_import.assert_called_once_with(image_name, url,
                                             image_meta,
                                             remote_host=None)

    @mock.patch("zvmsdk.imageops.ImageOps.image_export")
    def test_image_export(self, image_export):
        image_name = '95a4da37-9f9b-4fb2-841f-f0bb441b7544'
        dest_url = "file:///install/temp/test.img"
        self.api.image_export(image_name, dest_url)
        image_export.assert_called_once_with(image_name, dest_url,
                                             None)

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', '', '',
                                  '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_logon_by(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        logon_by = 'BYUSER12'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              logon_by=logon_by)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', '', '',
                                  '', logon_by)

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_logon_by_lowercase(self, create_vm):
        self.api.guest_create(self.userid, 1, 1024, [], 'profile', 10, '4G',
                              logon_by='byuser12')
        create_vm.assert_called_once_with(self.userid, 1, 1024, [],
                                  'profile', 10, '4G',
                                  '', '', '', [], {}, '', None, '', '', '',
                                  '', 'BYUSER12')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_invalid_logon_by(self, create_vm):
        for bad in ('USER1 USER2', 'TOOLONGID1', 'BAD$ID', 123):
            self.assertRaises(exception.SDKInvalidInputFormat,
                              self.api.guest_create, self.userid, 1, 1024,
                              [], 'profile', 10, '4G', logon_by=bad)
        create_vm.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_account(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        account = "dummy account"

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              account=account)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, account, None, '', '',
                                  '', '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_cpupool(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        cschedule = 'POOL1'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              cschedule=cschedule)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, cschedule, '',
                                  '', '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_share(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        cshare = 'RELATIVE 125'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              cshare=cshare)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', cshare, '',
                                  '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_rdomain(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        rdomain = 'Z15ONLY'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              rdomain=rdomain)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', '',
                                  rdomain, '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_pcif(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        pcif = '100:200'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              pcif=pcif)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', '',
                                  '', pcif, '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_comment(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        comment_list = ["dummy account", "this is a test"]

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem,
                              comment_list=comment_list)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, user_profile, max_cpu, max_mem,
                                  '', '', '', [], {}, '', comment_list, '',
                                  '', '', '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_default_profile(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = ''
        max_cpu = 10
        max_mem = '4G'
        base.set_conf('zvm', 'user_profile', 'abc')

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                  disk_list, 'abc', max_cpu, max_mem,
                                  '', '', '', [], {}, '', None, '', '', '',
                                  '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_no_disk_pool(self, create_vm):
        disk_list = [{'size': '1g', 'is_boot_disk': True,
                      'disk_pool': 'ECKD: eckdpool1'},
                     {'size': '1g', 'format': 'ext3'},
                     {'size': '1g', 'format': 'swap'}]
        vcpus = 1
        memory = 1024
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        base.set_conf('zvm', 'disk_pool', None)
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create, self.userid, vcpus,
                          memory, disk_list, user_profile,
                          max_cpu, max_mem)
        create_vm.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_multiple_disk_pool(self, create_vm):
        disk_list = [{'size': '1g', 'is_boot_disk': True}]
        vcpus = 1
        memory = 1024
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        base.set_conf('zvm', 'disk_pool', 'ECKD:fakepool,ECKD:fakepool1')
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create, self.userid, vcpus,
                          memory, disk_list, user_profile,
                          max_cpu, max_mem)
        create_vm.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_single_disk_pool(self, create_vm):
        disk_list = [{'size': '1g', 'is_boot_disk': True}]
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        base.set_conf('zvm', 'disk_pool', 'ECKD:fakepool')
        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile, max_cpu, max_mem)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                          disk_list, user_profile, max_cpu, max_mem,
                                          '', '', '', [], {}, '', None, '', '', '',
                                          '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_no_disk_pool_swap_only(self, create_vm):
        disk_list = [{'size': '1g', 'format': 'swap'}]
        vcpus = 1
        memory = 1024
        user_profile = 'profile'
        base.set_conf('zvm', 'disk_pool', None)
        base.set_conf('zvm', 'swap_force_mdisk', False)
        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                          disk_list, user_profile, 32, '64G',
                                          '', '', '', [], {}, '', None, '',
                                          '', '', '', '')

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_no_disk_pool_force_mdisk(self, create_vm):
        disk_list = [{'size': '1g', 'is_boot_disk': True,
                      'disk_pool': 'ECKD: eckdpool1'},
                     {'size': '1g', 'format': 'ext3'},
                     {'size': '1g', 'format': 'swap'}]
        vcpus = 1
        memory = 1024
        user_profile = 'profile'
        max_cpu = 10
        max_mem = '4G'
        # should be no side effect at all
        base.set_conf('zvm', 'swap_force_mdisk', True)
        base.set_conf('zvm', 'disk_pool', None)
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create, self.userid, vcpus,
                          memory, disk_list, user_profile,
                          max_cpu, max_mem)
        create_vm.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_no_disk_pool_swap_only_force_mdisk(self, create_vm):
        disk_list = [{'size': '1g', 'format': 'swap'}]
        vcpus = 1
        memory = 1024
        user_profile = 'profile'
        base.set_conf('zvm', 'disk_pool', None)
        base.set_conf('zvm', 'swap_force_mdisk', True)
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create, self.userid, vcpus,
                          memory, disk_list, user_profile)

    @mock.patch("zvmsdk.vmops.VMOps.create_vm")
    def test_guest_create_with_default_max_cpu_memory(self, create_vm):
        vcpus = 1
        memory = 1024
        disk_list = []
        user_profile = 'profile'

        self.api.guest_create(self.userid, vcpus, memory, disk_list,
                              user_profile)
        create_vm.assert_called_once_with(self.userid, vcpus, memory,
                                          disk_list, user_profile, 32, '64G',
                                          '', '', '', [], {}, '', None, '',
                                          '', '', '', '')

    @mock.patch("zvmsdk.imageops.ImageOps.image_query")
    def test_image_query(self, image_query):
        imagekeyword = 'eae09a9f_7958_4024_a58c_83d3b2fc0aab'
        self.api.image_query(imagekeyword)
        image_query.assert_called_once_with(imagekeyword)

    @mock.patch("zvmsdk.vmops.VMOps.delete_vm")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_delete(self, cge, delete_vm):
        cge.return_value = True
        self.api.guest_delete(self.userid)
        cge.assert_called_once_with(self.userid, raise_exc=False)
        delete_vm.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.delete_vm")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_delete_userid_in_lower_case(self, cge, delete_vm):
        cge.return_value = True
        self.api.guest_delete('testuid')
        cge.assert_called_once_with(self.userid, raise_exc=False)
        delete_vm.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_delete_not_exist(self, cge, cue):
        cge.return_value = False
        cue.return_value = False
        self.api.guest_delete(self.userid)
        cge.assert_called_once_with(self.userid, raise_exc=False)
        cue.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_delete_not_exist_in_db(self, cge, cue):
        cge.return_value = False
        cue.return_value = True
        self.assertRaises(exception.SDKObjectNotExistError,
                          self.api.guest_delete, self.userid)
        cge.assert_called_once_with(self.userid, raise_exc=False)
        cue.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.database.FCPDbOperator.get_all")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_select_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename(self, cge, rename_guest, cue, get_guest,
                          switch_select, fcp_get_all):
        # the decorator checks old_userid, new_userid is checked on the table
        cge.return_value = True
        get_guest.return_value = None
        cue.return_value = False
        switch_select.return_value = []
        # an FCP of another guest, and one that is not attached
        fcp_get_all.return_value = [
            {'assigner_id': 'OTHERVM', 'owner': 'OTHERVM'},
            {'assigner_id': '', 'owner': 'NONE'}]
        rename_guest.return_value = {'old_userid': 'OLDVM01', 'new_userid': 'NEWVM01'}
        res = self.api.guest_rename('OLDVM01', 'NEWVM01')
        self.assertEqual(res, {'old_userid': 'OLDVM01', 'new_userid': 'NEWVM01'})
        get_guest.assert_called_once_with('NEWVM01')
        cue.assert_called_once_with('NEWVM01')
        switch_select.assert_called_once_with('NEWVM01')
        rename_guest.assert_called_once_with('OLDVM01', 'NEWVM01')

    @mock.patch("zvmsdk.database.FCPDbOperator.get_all")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_select_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_has_leftover_switch_records(
            self, cge, rename_guest, cue, get_guest, switch_select,
            fcp_get_all):
        # e.g. a guest deletion that failed half-way: the switch table
        # would reject the rename after the directory is renamed
        cge.return_value = True
        get_guest.return_value = None
        cue.return_value = False
        switch_select.return_value = [
            {'userid': 'NEWVM01', 'interface': '1000', 'switch': 'VSW1'}]
        fcp_get_all.return_value = []
        self.assertRaises(exception.SDKObjectAlreadyExistError,
                          self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.FCPDbOperator.get_all")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_select_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_has_leftover_fcp_records(
            self, cge, rename_guest, cue, get_guest, switch_select,
            fcp_get_all):
        cge.return_value = True
        get_guest.return_value = None
        cue.return_value = False
        switch_select.return_value = []
        for fcp in ({'assigner_id': 'NEWVM01', 'owner': 'NONE'},
                    {'assigner_id': '', 'owner': 'NEWVM01'},
                    # the columns are case insensitive in the database
                    {'assigner_id': 'newvm01', 'owner': 'NONE'}):
            fcp_get_all.return_value = [
                {'assigner_id': 'OTHERVM', 'owner': 'OTHERVM'}, fcp]
            self.assertRaises(exception.SDKObjectAlreadyExistError,
                              self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.FCPDbOperator.get_all")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_select_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_named_none(self, cge, rename_guest, cue,
                                         get_guest, switch_select,
                                         fcp_get_all):
        # 'NONE' is the owner of the FCP devices that are not attached, it
        # must not make a guest called NONE impossible
        cge.return_value = True
        get_guest.return_value = None
        cue.return_value = False
        switch_select.return_value = []
        fcp_get_all.return_value = [{'assigner_id': '', 'owner': 'NONE'}]
        self.api.guest_rename('OLDVM01', 'NONE')
        rename_guest.assert_called_once_with('OLDVM01', 'NONE')

    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_old_not_exist(self, cge, rename_guest):
        cge.side_effect = exception.SDKObjectNotExistError(
            obj_desc="Guest 'OLDVM01'", modID='guest')
        self.assertRaises(exception.SDKObjectNotExistError,
                          self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_exists_in_db(self, cge, rename_guest, cue,
                                           get_guest):
        cge.return_value = True
        get_guest.return_value = ('id', 'NEWVM01', '', '0', '')
        cue.return_value = False
        self.assertRaises(exception.SDKObjectAlreadyExistError,
                          self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_is_stale_migrated_record(self, cge,
                                                       rename_guest, cue,
                                                       get_guest):
        # guest_list() hides the guests marked as migrated, but the row
        # is still there and would break the UNIQUE userid constraint. The
        # table is queried directly, check_guests_exist_in_db is not used
        # for new_userid.
        cge.return_value = True
        get_guest.return_value = ('id', 'NEWVM01', '', '0',
                                  '{"migrated": 1}')
        cue.return_value = False
        self.assertRaises(exception.SDKObjectAlreadyExistError,
                          self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        # only the decorator called it, for old_userid
        cge.assert_called_once_with(['OLDVM01'])
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_new_exists_only_on_zvm(self, cge, rename_guest, cue,
                                                 get_guest):
        cge.return_value = True
        get_guest.return_value = None
        cue.return_value = True
        self.assertRaises(exception.SDKObjectAlreadyExistError,
                          self.api.guest_rename, 'OLDVM01', 'NEWVM01')
        cue.assert_called_once_with('NEWVM01')
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_invalid_userid(self, cge):
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_rename, 'OLDVM01', 'TOOLONGUSERID')
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_rename, 'OLDVM01', 'BAD*ID')
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_rename, 'OLDVM01', '')

    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_invalid_new_userid_formats(self, cge, rename_guest):
        for bad in ('NEWVM0123', 'NEW VM', 'NEW-VM', 'NEW_VM', 'NEW.VM',
                    ' ', None, 123, 'NEWVM01\n'):
            self.assertRaises(exception.SDKInvalidInputFormat,
                              self.api.guest_rename, 'OLDVM01', bad)
        # invalid input must be rejected before the new_userid checks/rename
        rename_guest.assert_not_called()

    @mock.patch("zvmsdk.database.FCPDbOperator.get_all")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_select_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.vmops.VMOps.rename_guest")
    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    def test_guest_rename_valid_new_userid_formats(self, cge, rename_guest,
                                                   cue, get_guest,
                                                   switch_select,
                                                   fcp_get_all):
        cue.return_value = False
        get_guest.return_value = None
        switch_select.return_value = []
        fcp_get_all.return_value = []
        # 1 and 8 characters are the boundaries, lowercase is accepted
        # and converted to uppercase
        for new, expected in (('A', 'A'), ('NEWVM123', 'NEWVM123'),
                              ('newvm01', 'NEWVM01'), ('1234', '1234')):
            cge.reset_mock()
            rename_guest.reset_mock()
            cge.return_value = True
            self.api.guest_rename('oldvm01', new)
            rename_guest.assert_called_once_with('OLDVM01', expected)

    @mock.patch("zvmsdk.monitor.ZVMMonitor.inspect_stats")
    def test_guest_inspect_cpus_list(self, inspect_stats):
        self.api.guest_inspect_stats(self.userid_list)
        inspect_stats.assert_called_once_with(self.userid_list)

    @mock.patch("zvmsdk.monitor.ZVMMonitor.inspect_stats")
    def test_guest_inspect_cpus_single(self, inspect_stats):
        self.api.guest_inspect_stats(self.userid)
        inspect_stats.assert_called_once_with([self.userid])

    @mock.patch("zvmsdk.monitor.ZVMMonitor.inspect_vnics")
    def test_guest_inspect_vnics_list(self, inspect_vnics):
        self.api.guest_inspect_vnics(self.userid_list)
        inspect_vnics.assert_called_once_with(self.userid_list)

    @mock.patch("zvmsdk.monitor.ZVMMonitor.inspect_vnics")
    def test_guest_inspect_vnics_single(self, inspect_vnics):
        self.api.guest_inspect_vnics(self.userid)
        inspect_vnics.assert_called_once_with([self.userid])

    @mock.patch("zvmsdk.vmops.VMOps.guest_stop")
    def test_guest_stop(self, gs):
        self.api.guest_stop(self.userid)
        gs.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.guest_stop")
    def test_guest_stop_with_timeout(self, gs):
        self.api.guest_stop(self.userid, timeout=300)
        gs.assert_called_once_with(self.userid, timeout=300)

    @mock.patch("zvmsdk.vmops.VMOps.guest_softstop")
    def test_guest_softstop(self, gss):
        self.api.guest_softstop(self.userid, timeout=300)
        gss.assert_called_once_with(self.userid, timeout=300)

    @mock.patch("zvmsdk.vmops.VMOps.guest_pause")
    def test_guest_pause(self, gp):
        self.api.guest_pause(self.userid)
        gp.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.guest_unpause")
    def test_guest_unpause(self, gup):
        self.api.guest_unpause(self.userid)
        gup.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.vmops.VMOps.guest_config_minidisks")
    def test_guest_process_additional_disks(self, config_disks):
        disk_list = [{'vdev': '0101',
                      'format': 'ext3',
                      'mntdir': '/mnt/0101'}]
        self.api.guest_config_minidisks(self.userid, disk_list)
        config_disks.assert_called_once_with(self.userid, disk_list)

    @mock.patch("zvmsdk.imageops.ImageOps.image_delete")
    def test_image_delete(self, image_delete):
        image_name = 'eae09a9f_7958_4024_a58c_83d3b2fc0aab'
        self.api.image_delete(image_name)
        image_delete.assert_called_once_with(image_name)

    def test_set_vswitch(self):
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.vswitch_set,
                          "vswitch_name", unknown='fake_id')

    @mock.patch("zvmsdk.vmops.VMOps.create_disks")
    def test_guest_add_disks(self, cds):
        disk_list = [{'size': '1g'}]
        self.api.guest_create_disks(self.userid, disk_list)
        cds.assert_called_once_with(self.userid, disk_list)

    @mock.patch("zvmsdk.vmops.VMOps.create_disks")
    def test_guest_add_disks_no_disk_pool(self, cds):
        disk_list = [{'size': '1g', 'is_boot_disk': True,
                      'disk_pool': 'ECKD: eckdpool1'},
                     {'size': '1g', 'format': 'ext3'}]
        base.set_conf('zvm', 'disk_pool', None)
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_disks, self.userid, disk_list)
        cds.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_disks")
    def test_guest_add_disks_single_disk_pool(self, cds):
        disk_list = [{'size': '1g', 'is_boot_disk': True}]
        base.set_conf('zvm', 'disk_pool', "ECKD:fakepool")
        self.api.guest_create_disks(self.userid, disk_list)
        cds.assert_called_once_with(self.userid, disk_list)

    @mock.patch("zvmsdk.vmops.VMOps.create_disks")
    def test_guest_add_disks_multiple_disk_pool(self, cds):
        disk_list = [{'size': '1g', 'is_boot_disk': True}]
        base.set_conf('zvm', 'disk_pool', "ECKD:fakepool,ECKD:fakepool1")
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_disks, self.userid, disk_list)
        cds.asssert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.create_disks")
    def test_guest_add_disks_nothing_to_do(self, cds):
        self.api.guest_create_disks('userid', [])
        cds.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.delete_disks")
    def test_guest_delete_disks(self, dds):
        vdev_list = ['0102', '0103']
        self.api.guest_delete_disks(self.userid, vdev_list)
        dds.assert_called_once_with(self.userid, vdev_list)

    @mock.patch("zvmsdk.vmops.VMOps.live_resize_cpus")
    def test_guest_live_resize_cpus(self, live_resize_cpus):
        cpu_cnt = 3
        cpu_share = 'RELATIVE 100'
        self.api.guest_live_resize_cpus(self.userid, cpu_cnt, cpu_share)
        live_resize_cpus.assert_called_once_with(self.userid, cpu_cnt, cpu_share)

    @mock.patch("zvmsdk.vmops.VMOps.resize_cpus")
    def test_guest_resize_cpus(self, resize_cpus):
        cpu_cnt = 3
        cpu_share = 'RELATIVE 100'
        self.api.guest_resize_cpus(self.userid, cpu_cnt, cpu_share)
        resize_cpus.assert_called_once_with(self.userid, cpu_cnt, cpu_share)

    @mock.patch("zvmsdk.vmops.VMOps.live_resize_memory")
    def test_guest_live_resize_mem(self, live_resize_memory):
        size = "1024m"
        self.api.guest_live_resize_mem(self.userid, size)
        live_resize_memory.assert_called_once_with(self.userid, size)

    @mock.patch("zvmsdk.vmops.VMOps.resize_memory")
    def test_guest_resize_mem(self, resize_memory):
        size = "2g"
        self.api.guest_resize_mem(self.userid, size)
        resize_memory.assert_called_once_with(self.userid, size)

    @mock.patch("zvmsdk.vmops.VMOps.guest_grow_root_volume")
    def test_guest_grow_root_volume(self, grow_root_volume):
        os_version = "RHEL7.8"
        self.api.guest_grow_root_volume(self.userid, os_version)
        grow_root_volume.assert_called_once_with(self.userid, os_version)

    @mock.patch("zvmsdk.networkops.NetworkOPS.grant_user_to_vswitch")
    def test_vswitch_grant_user(self, guv):
        self.api.vswitch_grant_user("testvsw", self.userid)
        guv.assert_called_once_with("testvsw", self.userid)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.attach_volume_to_instance")
    def test_volume_attach(self, mock_attach):
        connection_info = {'platform': 'x86_64',
                           'ip': '1.2.3.4',
                           'os_version': 'rhel7',
                           'multipath': False,
                           'target_wwpn': '1111',
                           'target_lun': '2222',
                           'zvm_fcp': 'b83c',
                           'assigner_id': 'user1'}
        self.api.volume_attach(connection_info)
        mock_attach.assert_called_once_with(connection_info)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI.volume_refresh_bootmap")
    def test_refresh_bootmap(self, mock_attach):
        fcpchannel = ['5d71']
        wwpn = ['5005076802100c1b', '5005076802200c1b']
        lun = '01000000000000'
        wwid = '600507640083826de00000000000605b'
        fcp_template_id = 'fake_tmpl_id'
        self.api.volume_refresh_bootmap(fcpchannel, wwpn, lun, wwid, fcp_template_id=fcp_template_id)
        mock_attach.assert_called_once_with(fcpchannel, wwpn, lun, wwid=wwid,
                                            transportfiles=None, guest_networks=None,
                                            fcp_template_id=fcp_template_id)

    @mock.patch("zvmsdk.volumeop.VolumeOperatorAPI."
                "detach_volume_from_instance")
    def test_volume_detach(self, mock_detach):
        connection_info = {'platform': 'x86_64',
                           'ip': '1.2.3.4',
                           'os_version': 'rhel7',
                           'multipath': False,
                           'target_wwpn': '1111',
                           'target_lun': '2222',
                           'zvm_fcp': 'b83c',
                           'assigner_id': 'user1'}
        self.api.volume_detach(connection_info)
        mock_detach.assert_called_once_with(connection_info)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_adapters_info")
    @mock.patch("zvmsdk.database.GuestDbOperator.add_guest_registered")
    @mock.patch("zvmsdk.database.NetworkDbOperator.switch_add_record")
    def test_guest_register(self, networkdb_add, guestdb_reg,
                              get_adapters_info, chk_usr):
        networkdb_add.return_value = ''
        guestdb_reg.return_value = ''
        adapters = [{'adapter_address': '1000',
                     'adapter_status': '02',
                     'lan_owner': 'SYSTEM',
                     'lan_name': 'VSC11590',
                     'mac_address': '02:55:36:EF:50:91',
                     'mac_ip_version': '4',
                     'mac_ip_address': '1.2.3.4'}]
        get_adapters_info.return_value = adapters
        chk_usr.return_value = True

        meta_data = 'rhel7'
        net_set = '1'
        port_macs = {'EF5091': '6e2ecc4f-14a2-4f33-9f12-5ac4a42f97e7',
                     '69FCF1': '389dee5e-7b03-405c-b1e8-7c9c235d1425'
                    }

        self.api.guest_register(self.userid, meta_data, net_set, port_macs)
        networkdb_add.assert_called_once_with(self.userid, '1000',
                                              '6e2ecc4f-14a2-4f33-9f12'
                                              '-5ac4a42f97e7',
                                              'VSC11590')
        guestdb_reg.assert_called_once_with(self.userid, 'rhel7', '1')
        get_adapters_info.assert_called_once_with(self.userid)
        chk_usr.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_adapters_info")
    @mock.patch("zvmsdk.database.GuestDbOperator.add_guest_registered")
    @mock.patch("zvmsdk.database.NetworkDbOperator.switch_add_record")
    def test_guest_register_invalid_portmacs(self, networkdb_add, guestdb_reg,
                              get_adapters_info, chk_usr):
        networkdb_add.return_value = ''
        guestdb_reg.return_value = ''
        adapters = [{'adapter_address': '1000',
                     'adapter_status': '02',
                     'lan_owner': 'SYSTEM',
                     'lan_name': 'VSC11590',
                     'mac_address': '02:55:36:EF:50:91',
                     'mac_ip_version': '4',
                     'mac_ip_address': '1.2.3.4'}]
        get_adapters_info.return_value = adapters
        chk_usr.return_value = True

        meta_data = 'rhel7'
        net_set = '1'
        port_macs = '6e2ecc4f-14a2-4f33-9f12-5ac4a42f97e7'

        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_register,
                          self.userid, meta_data, net_set, port_macs)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_adapters_info")
    @mock.patch("zvmsdk.database.GuestDbOperator.add_guest_registered")
    @mock.patch("zvmsdk.database.NetworkDbOperator.switch_add_record")
    def test_guest_register_no_port_macs(self, networkdb_add, guestdb_reg,
                              get_adapters_info, chk_usr):
        networkdb_add.return_value = ''
        guestdb_reg.return_value = ''
        adapters = [{'adapter_address': '1000',
                     'adapter_status': '02',
                     'lan_owner': 'SYSTEM',
                     'lan_name': 'VSC11590',
                     'mac_address': '02:55:36:EF:50:91',
                     'mac_ip_version': '4',
                     'mac_ip_address': '1.2.3.4'}]
        get_adapters_info.return_value = adapters
        chk_usr.return_value = True

        meta_data = 'rhel7'
        net_set = '1'

        self.api.guest_register(self.userid, meta_data, net_set)
        networkdb_add.assert_called_once_with(self.userid, '1000',
                                              None,
                                              'VSC11590')
        guestdb_reg.assert_called_once_with(self.userid, 'rhel7', '1')
        get_adapters_info.assert_called_once_with(self.userid)
        chk_usr.assert_called_once_with(self.userid)

    @mock.patch("zvmsdk.utils.check_userid_exist")
    @mock.patch("zvmsdk.smtclient.SMTClient.get_adapters_info")
    @mock.patch("zvmsdk.database.GuestDbOperator.add_guest_registered")
    @mock.patch("zvmsdk.database.NetworkDbOperator.switch_add_record")
    @mock.patch("zvmsdk.database.GuestDbOperator.update_guest_by_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_comments_by_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_migrated_guest_list")
    @mock.patch("zvmsdk.database.GuestDbOperator.get_guest_by_userid")
    def test_guest_register_guest_in_db(self, get_guest, get_mig_guest,
                              get_comments, update_guest, networkdb_add,
                              guestdb_reg, get_adapters_info, chk_usr):
        get_guest.return_value = 'fake_guest'
        get_mig_guest.return_value = self.userid + ' other info'
        get_comments.return_value = {'migrated': 1}
        update_guest.return_value = ''
        # Below mocks shall not be called
        networkdb_add.return_value = ''
        guestdb_reg.return_value = ''
        get_adapters_info.return_value = []
        chk_usr.return_value = True

        meta_data = 'rhel7'
        net_set = '1'

        self.api.guest_register(self.userid, meta_data, net_set)
        get_guest.assert_called_once_with(self.userid)
        get_mig_guest.assert_called_once_with()
        get_comments.assert_called_once_with(self.userid)
        update_guest.assert_called_once_with(self.userid,
                                             comments={'migrated': 0})
        chk_usr.assert_called_once_with(self.userid)

        networkdb_add.assert_not_called()
        guestdb_reg.assert_not_called()
        get_adapters_info.assert_not_called()

    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_delete_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.delete_guest_by_userid")
    def test_guest_deregister(self, guestdb_del, networkdb_del, chk_db):
        guestdb_del.return_value = ''
        networkdb_del.return_value = ''
        chk_db.return_value = True
        self.api.guest_deregister(self.userid)
        guestdb_del.assert_called_once_with(self.userid)
        networkdb_del.assert_called_once_with(self.userid)
        chk_db.assert_called_once_with(self.userid, raise_exc=False)

    @mock.patch("zvmsdk.vmops.VMOps.check_guests_exist_in_db")
    @mock.patch("zvmsdk.database.NetworkDbOperator."
                "switch_delete_record_for_userid")
    @mock.patch("zvmsdk.database.GuestDbOperator.delete_guest_by_userid")
    def test_guest_deregister_not_exists(self, guestdb_del,
                                         networkdb_del, chk_db):
        guestdb_del.return_value = ''
        networkdb_del.return_value = ''
        chk_db.return_value = False
        self.api.guest_deregister(self.userid)
        guestdb_del.assert_called_once_with(self.userid)
        networkdb_del.assert_called_once_with(self.userid)
        chk_db.assert_called_once_with(self.userid, raise_exc=False)

    @mock.patch("zvmsdk.hostops.HOSTOps.guest_list")
    def test_host_get_guest_list(self, guest_list):
        self.api.host_get_guest_list()
        guest_list.assert_called_once_with()

    @mock.patch("zvmsdk.hostops.HOSTOps.get_events")
    def test_host_get_events(self, get_events):
        get_events.return_value = {'events': []}
        result = self.api.host_get_events(since=1, timeout=2)
        get_events.assert_called_once_with(1, 2)
        self.assertEqual({'events': []}, result)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_pcif_list")
    def test_host_get_pcif_list(self, get_pcif_list):
        pcif_list = [{"pcif": "0000015E", "status": "ATTACHED",
                      "userid": "IIM00CA", "state": "ENABLED",
                      "type": "NETH"},
                     {"pcif": "0000015F", "status": "FREE",
                      "userid": "", "state": "DISABLED",
                      "type": "NETH"}]
        get_pcif_list.return_value = pcif_list
        result = self.api.host_get_pcif_list()
        get_pcif_list.assert_called_once_with()
        self.assertEqual(pcif_list, result)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_pcif_list")
    def test_host_get_pcif_list_empty(self, get_pcif_list):
        get_pcif_list.return_value = []
        result = self.api.host_get_pcif_list()
        get_pcif_list.assert_called_once_with()
        self.assertEqual([], result)

    @mock.patch("zvmsdk.smtclient.SMTClient.get_pcif_list")
    def test_host_get_pcif_list_error(self, get_pcif_list):
        get_pcif_list.side_effect = exception.SDKInternalError(msg="fake")
        self.assertRaises(exception.SDKInternalError,
                          self.api.host_get_pcif_list)
        get_pcif_list.assert_called_once_with()

    @mock.patch("zvmsdk.hostops.HOSTOps.diskpool_get_volumes")
    def test_host_get_diskpool_volumes(self, diskpool_vols):
        base.set_conf('zvm', 'disk_pool', None)
        disk_pool = 'ECKD:IAS1PL'
        result = self.api.host_get_diskpool_volumes(disk_pool)
        diskpool_vols.assert_called_once_with('ECKD:IAS1PL')
        # Test disk_pool is None
        disk_pool = None
        try:
            self.api.host_get_diskpool_volumes(disk_pool)
        except Exception as exc:
            errmsg = ("Invalid disk_pool input None, disk_pool should be"
                      " configured for sdkserver.")
            result = errmsg in six.text_type(exc)
            self.assertEqual(result, True)
            pass

        # Test multiple disk pool
        base.set_conf('zvm', 'disk_pool', "ECKD:fakepool,ECKD:fakepool1")
        disk_pool = None
        try:
            self.api.host_get_diskpool_volumes(disk_pool)
        except Exception as exc:
            errmsg = ("disk_pool input is required if multiple disk_pool"
                      " is configured for sdkserver.")
            result = errmsg in six.text_type(exc)
            self.assertEqual(result, True)
            pass

    @mock.patch("zvmsdk.hostops.HOSTOps.get_volume_info")
    def test_host_get_volume_info(self, volume_info):
        volume = 'VOLUM1'
        result = self.api.host_get_volume_info(volume)
        volume_info.assert_called_once_with(volume)
        # Test volume is None
        volume = None
        try:
            self.api.host_get_volume_info(volume)
        except Exception as exc:
            errmsg = ("Invalid volume input None, volume"
                      " must be specified.")
            result = errmsg in six.text_type(exc)
            self.assertEqual(result, True)
            pass

    @mock.patch("zvmsdk.hostops.HOSTOps.diskpool_get_info")
    def test_host_diskpool_get_info(self, dp_info):
        # Disk Pool is None and details is False
        base.set_conf('zvm', 'disk_pool', None)
        results = self.api.host_diskpool_get_info()
        self.assertEqual(results['disk_total'], 0)
        self.assertEqual(results['disk_available'], 0)
        self.assertEqual(results['disk_used'], 0)
        dp_info.assert_not_called()

        # Disk Pool is fakepool and details is False
        base.set_conf('zvm', 'disk_pool', 'eckd:fakepool')
        dp_info.return_value = {
            "disk_total": 406105,
            "disk_used": 367263,
            "disk_available": 38843,
        }
        results = self.api.host_diskpool_get_info()
        self.assertEqual(results['disk_total'], 406105)
        self.assertEqual(results['disk_available'], 38843)
        self.assertEqual(results['disk_used'], 367263)
        dp_info.assert_called_once_with("fakepool", False)

        # Disk Pool is fakepool, fakepool2 and details is False
        base.set_conf('zvm', 'disk_pool', 'eckd:fakepool1,eckd:fakepool2')
        dp_info.side_effect = [{"disk_total": 50, "disk_used": 30, "disk_available": 20},
                                {"disk_total": 40, "disk_used": 20, "disk_available": 20}]
        results = self.api.host_diskpool_get_info()
        self.assertEqual(results['disk_total'], 90)
        self.assertEqual(results['disk_available'], 40)
        self.assertEqual(results['disk_used'], 50)
        dp_info.assert_has_calls([mock.call('fakepool1', False), mock.call('fakepool2', False)])

    @mock.patch("zvmsdk.hostops.HOSTOps.diskpool_get_info")
    def test_host_diskpool_get_info_with_details(self, dp_info):
        # Disk Pool is None and details is True
        base.set_conf('zvm', 'disk_pool', None)
        results = self.api.host_diskpool_get_info(details=True)
        self.assertEqual(results, {})
        dp_info.assert_not_called()

        # Disk Pool is fakepool and details is True
        base.set_conf('zvm', 'disk_pool', 'eckd:fakepool')
        disk_pool_details = {
            'fakepool': [
                {'volume_name': 'vol1',
                 'device_type': 'type1',
                 'start_cylinder': '100',
                 'free_size': '1456',
                 'dasd_group': 'poolname',
                 'region_name': 'vol1'
                 }
            ]
        }
        dp_info.return_value = disk_pool_details
        results = self.api.host_diskpool_get_info(details=True)
        self.assertEqual(results, disk_pool_details)
        dp_info.assert_called_once_with("fakepool", True)

        # Disk Pool is fakepool1, fakepool2 and details is True
        base.set_conf('zvm', 'disk_pool', 'eckd:fakepool1,eckd:fakepool2')
        disk_pool_details = {
            'fakepool1': [
                {
                    'volume_name': 'vol1',
                    'device_type': 'type1',
                    'start_cylinder': '100',
                    'free_size': '1456',
                    'dasd_group': 'poolname',
                    'region_name': 'vol1'
                 },
                 {
                     'volume_name': 'vol2',
                     'device_type': 'typ1',
                     'start_cylinder': '3000',
                     'free_size': '15291',
                     'dasd_group': 'poolname',
                     'region_name': 'vol2'
                 }],
             'fakepool2': [
                 {
                     'volume_name': 'vol1',
                     'device_type': 'type1',
                     'start_cylinder': '100',
                     'free_size': '1456',
                     'dasd_group': 'poolname',
                     'region_name': 'vol1'
                 },
                 {
                     'volume_name': 'vol2',
                     'device_type': 'typ1',
                     'start_cylinder': '3000',
                     'free_size': '15291',
                     'dasd_group': 'poolname',
                     'region_name': 'vol2'
                  }
             ]
         }
        dp_info.return_value = disk_pool_details
        results = self.api.host_diskpool_get_info(details=True)
        self.assertEqual(results, disk_pool_details)
        dp_info.assert_has_calls([mock.call('fakepool1', True), mock.call('fakepool2', True)])

    # ------------------------------------------------------------------
    # guest_create_network_interface
    # ------------------------------------------------------------------
    @mock.patch('zvmsdk.networkops.NetworkOPS.create_nic')
    @mock.patch('zvmsdk.networkops.NetworkOPS.network_configuration')
    def test_guest_create_network_interface_old_call_no_ip_addr(self, mock_net_config, mock_create_nic):
        mock_create_nic.return_value = '1000'
        guest_networks = [{'nic_vdev': '1000'}]
        result = self.api.guest_create_network_interface(self.userid, 'rhel7', guest_networks)
        mock_create_nic.assert_called_once_with(self.userid, vdev='1000', nic_id=None, mac_addr=None, active=False)
        mock_net_config.assert_called_once_with(self.userid, 'rhel7', [{'nic_vdev': '1000'}], active=False)
        self.assertEqual(result, [{'nic_vdev': '1000'}])

    @mock.patch('zvmsdk.networkops.NetworkOPS.create_nic')
    @mock.patch('zvmsdk.networkops.NetworkOPS.network_configuration')
    def test_guest_create_network_interface_with_ip_addr(self, mock_net_config, mock_create_nic):
        mock_create_nic.return_value = '1000'
        guest_networks = [{'nic_vdev': '1000', 'ip_addr': '192.168.1.10', 'cidr': '192.168.1.0/24'}]
        result = self.api.guest_create_network_interface(self.userid, 'rhel7', guest_networks)
        mock_create_nic.assert_called_once_with(self.userid, vdev='1000', nic_id=None, mac_addr=None, active=False)
        mock_net_config.assert_called_once_with(
            self.userid, 'rhel7',
            [{'nic_vdev': '1000', 'ip_addr': '192.168.1.10',
              'cidr': '192.168.1.0/24'}],
            active=False)
        self.assertEqual(result, [{'nic_vdev': '1000', 'ip_addr': '192.168.1.10', 'cidr': '192.168.1.0/24'}])

    def test_guest_create_network_interface_empty_list(self):
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_network_interface,
                          self.userid, 'rhel7', [])

    def test_guest_create_network_interface_invalid_dns(self):
        guest_networks = [{'nic_vdev': '1000', 'dns_addr': 'not-a-list'}]
        self.assertRaises(exception.SDKInvalidInputTypes,
                          self.api.guest_create_network_interface,
                          self.userid, 'rhel7', guest_networks)

        guest_networks2 = [{'nic_vdev': '1000', 'dns_addr': [123]}]
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_network_interface,
                          self.userid, 'rhel7', guest_networks2)

    def test_guest_create_network_interface_invalid_mtu(self):
        guest_networks = [{'nic_vdev': '1000', 'mtu': 'invalid'}]
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_network_interface,
                          self.userid, 'rhel7', guest_networks)

        guest_networks2 = [{'nic_vdev': '1000', 'mtu': 100}]
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_create_network_interface,
                          self.userid, 'rhel7', guest_networks2)

    # ------------------------------------------------------------------
    # guest_configure_network_interface_ip
    # ------------------------------------------------------------------
    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip(self, mock_zdirect,
                                                  mock_chk):
        """Happy path: validates, delegates to networkops, returns the dict."""
        mock_chk.return_value = True
        guest_network = {'ip_addr': '192.168.1.10',
                         'gateway_addr': '192.168.1.1',
                         'cidr': '192.168.1.0/24'}
        result = self.api.guest_configure_network_interface_ip(
            self.userid, 'rhel7', guest_network, '00000110')
        # active defaults to False so the guest is not rebooted
        mock_zdirect.assert_called_once_with(self.userid, 'rhel7',
                                             '00000110', guest_network,
                                             active=False)
        self.assertEqual(result, guest_network)

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.smtclient.SMTClient.get_neth_interface_info')
    @mock.patch('zvmsdk.smtclient.SMTClient.is_rhcos')
    def test_guest_configure_network_interface_ip_rhcos(self, mock_is_rhcos,
                                                        mock_intf, mock_chk):
        """rhcos is rejected by networkops before any guest operation."""
        mock_chk.return_value = True
        mock_is_rhcos.return_value = True
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKFunctionNotImplementError,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhcos4', guest_network,
                          '00000110')
        mock_intf.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_invalid_pcif(self,
                                                               mock_zdirect,
                                                               mock_chk):
        """Trailing newline and non-str pcif are rejected."""
        mock_chk.return_value = True
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24'}
        for bad in ('110\n', 272, None, '', 'xyz', '123456789'):
            self.assertRaises(exception.SDKInvalidInputFormat,
                              self.api.guest_configure_network_interface_ip,
                              self.userid, 'rhel7', guest_network, bad)
        mock_zdirect.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    def test_guest_configure_network_interface_ip_invalid_ip(self, mock_chk):
        """Invalid ip_addr raises SDKInvalidInputFormat."""
        mock_chk.return_value = True
        guest_network = {'ip_addr': 'not-an-ip',
                         'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    def test_guest_configure_network_interface_ip_invalid_mac(self, mock_chk):
        """Invalid mac_addr raises SDKInvalidInputFormat."""
        mock_chk.return_value = True
        guest_network = {'mac_addr': 'ZZ:ZZ:ZZ:ZZ:ZZ:ZZ',
                         'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    def test_guest_configure_network_interface_ip_invalid_cidr(self, mock_chk):
        """Invalid cidr raises SDKInvalidInputFormat."""
        mock_chk.return_value = True
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': 'not-a-cidr'}
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    def test_guest_configure_network_interface_ip_missing_ip_addr(self, mock_chk):
        """Static method with no ip_addr raises SDKInvalidInputFormat."""
        mock_chk.return_value = True
        # method defaults to static when absent; ip_addr must be provided
        guest_network = {'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    def test_guest_configure_network_interface_ip_explicit_static_missing_ip(self,
                                                                              mock_chk):
        """Explicit method=static with no ip_addr raises SDKInvalidInputFormat."""
        mock_chk.return_value = True
        guest_network = {'method': 'static', 'cidr': '192.168.1.0/24'}
        self.assertRaises(exception.SDKInvalidInputFormat,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_dhcp(self, mock_zdirect,
                                                       mock_chk):
        """dhcp method: no ip/cidr required, passes validation."""
        mock_chk.return_value = True
        guest_network = {'method': 'dhcp'}
        result = self.api.guest_configure_network_interface_ip(
            self.userid, 'rhel7', guest_network, '00000110')
        mock_zdirect.assert_called_once()
        self.assertEqual(result, guest_network)

    @mock.patch("zvmsdk.networkops.NetworkOPS.attach_pcif")
    def test_guest_attach_pcif(self, attach_pcif):
        self.api.guest_attach_pcif(self.userid, '00000112', active=True)
        attach_pcif.assert_called_once_with(self.userid, '00000112',
                                            active=True)

    @mock.patch("zvmsdk.networkops.NetworkOPS.attach_pcif")
    def test_guest_attach_pcif_error(self, attach_pcif):
        attach_pcif.side_effect = exception.SDKInternalError(msg="fake")
        self.assertRaises(exception.SDKInternalError,
                          self.api.guest_attach_pcif, self.userid,
                          '00000112')

    @mock.patch("zvmsdk.networkops.NetworkOPS.zdirect_delete_network_configuration")
    def test_guest_detach_pcif(self, delete_conf):
        self.api.guest_detach_pcif(self.userid, 'sles15', '00000112',
                                   active=True)
        delete_conf.assert_called_once_with(self.userid, 'sles15',
                                            '00000112', active=True)

    @mock.patch("zvmsdk.networkops.NetworkOPS.zdirect_delete_network_configuration")
    def test_guest_detach_pcif_error(self, delete_conf):
        delete_conf.side_effect = exception.SDKInternalError(msg="fake")
        self.assertRaises(exception.SDKInternalError,
                          self.api.guest_detach_pcif, self.userid, 'rhel9',
                          '00000112')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.add_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_nic_id(self, mock_zdirect,
                                                         mock_add, mock_chk):
        """nic_id records the pcif with that port, no nic_id records none."""
        mock_chk.return_value = True
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24', 'nic_id': 'nic1'}
        self.api.guest_configure_network_interface_ip(
            self.userid, 'rhel7', guest_network, '00000110')
        mock_add.assert_called_once_with(self.userid, '00000110', 'nic1')

        mock_add.reset_mock()
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24'}
        self.api.guest_configure_network_interface_ip(
            self.userid, 'rhel7', guest_network, '00000110')
        mock_add.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.delete_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.add_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_record_first(
            self, mock_zdirect, mock_add, mock_del, mock_chk):
        """The record is written before the guest is configured."""
        mock_chk.return_value = True
        mock_add.return_value = True
        calls = mock.Mock()
        calls.attach_mock(mock_add, 'add')
        calls.attach_mock(mock_zdirect, 'zdirect')
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24', 'nic_id': 'nic1'}
        self.api.guest_configure_network_interface_ip(
            self.userid, 'rhel7', guest_network, '00000110')
        self.assertEqual(['add', 'zdirect'],
                         [c[0] for c in calls.mock_calls])
        mock_del.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.delete_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.add_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_record_db_failure(
            self, mock_zdirect, mock_add, mock_del, mock_chk):
        """A record failure is raised before the guest is touched."""
        mock_chk.return_value = True
        mock_add.side_effect = ValueError('db error')
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24', 'nic_id': 'nic1'}
        self.assertRaises(ValueError,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')
        mock_zdirect.assert_not_called()
        mock_del.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.delete_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.add_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_config_failure(
            self, mock_zdirect, mock_add, mock_del, mock_chk):
        """A record added by this call is removed if configuring fails."""
        mock_chk.return_value = True
        mock_add.return_value = True
        mock_zdirect.side_effect = exception.SDKBaseException(
            'config failed')
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24', 'nic_id': 'nic1'}
        self.assertRaises(exception.SDKBaseException,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')
        mock_del.assert_called_once_with(self.userid, '00000110')

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.networkops.NetworkOPS.delete_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.add_pcif_nic_record')
    @mock.patch('zvmsdk.networkops.NetworkOPS.zdirect_network_configuration')
    def test_guest_configure_network_interface_ip_config_failure_existing(
            self, mock_zdirect, mock_add, mock_del, mock_chk):
        """A record that already existed is kept if configuring fails."""
        mock_chk.return_value = True
        mock_add.return_value = False
        mock_zdirect.side_effect = exception.SDKBaseException(
            'config failed')
        guest_network = {'ip_addr': '192.168.1.10',
                         'cidr': '192.168.1.0/24', 'nic_id': 'nic1'}
        self.assertRaises(exception.SDKBaseException,
                          self.api.guest_configure_network_interface_ip,
                          self.userid, 'rhel7', guest_network, '00000110')
        mock_del.assert_not_called()

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.api.LOG.error')
    @mock.patch('zvmsdk.vmops.VMOps.live_migrate_vm')
    @mock.patch('zvmsdk.database.GuestDbOperator.get_comments_by_userid')
    @mock.patch('zvmsdk.database.GuestDbOperator.update_guest_by_userid')
    @mock.patch('zvmsdk.database.GuestDbOperator.get_guest_by_userid')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    def test_guest_live_migrate_auth_success(self, mock_exec, mock_get_guest,
                                             mock_update, mock_get_comments,
                                             mock_migrate, mock_log_error,
                                             mock_chk):
        mock_chk.return_value = True
        mock_get_comments.return_value = {}
        mock_get_guest.return_value = (self.userid, '', 'rhel7')
        dest_zcc = 'DESTZCC'

        self.api.guest_live_migrate(self.userid, dest_zcc, 'SSI1', {}, 'move')

        mock_log_error.assert_not_called()
        mock_exec.assert_called_once()
        cmd = mock_exec.call_args[0][1]
        self.assertIn(dest_zcc, cmd)
        self.assertFalse(cmd.endswith('\n'))

    @mock.patch('zvmsdk.utils.check_userid_exist')
    @mock.patch('zvmsdk.api.LOG.error')
    @mock.patch('zvmsdk.vmops.VMOps.live_migrate_vm')
    @mock.patch('zvmsdk.database.GuestDbOperator.get_comments_by_userid')
    @mock.patch('zvmsdk.database.GuestDbOperator.update_guest_by_userid')
    @mock.patch('zvmsdk.database.GuestDbOperator.get_guest_by_userid')
    @mock.patch('zvmsdk.smtclient.SMTClient.execute_cmd')
    def test_guest_live_migrate_auth_fail(self, mock_exec, mock_get_guest,
                                            mock_update, mock_get_comments,
                                            mock_migrate, mock_log_error,
                                            mock_chk):
        mock_chk.return_value = True
        mock_get_comments.return_value = {}
        mock_get_guest.return_value = (self.userid, '', 'rhel7')
        dest_zcc = 'DESTZCC'
        orig_err = 'smt auth error'
        mock_exec.side_effect = exception.SDKSMTRequestFailed(
            {'rc': 1, 'rs': 2}, orig_err)

        with self.assertRaises(exception.SDKSMTRequestFailed) as cm:
            self.api.guest_live_migrate(
                self.userid, dest_zcc, 'SSI1', {}, 'move')

        err_msg = cm.exception.format_message()
        self.assertIn(self.userid, err_msg)
        self.assertIn(dest_zcc, err_msg)
        self.assertIn(orig_err, err_msg)
        mock_log_error.assert_called_once_with(err_msg)
