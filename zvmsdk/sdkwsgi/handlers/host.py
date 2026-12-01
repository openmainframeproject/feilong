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

"""Handler for the root of the sdk API."""

import json

from zvmconnector import connector
from zvmsdk import config
from zvmsdk import log
from zvmsdk.sdkwsgi.handlers import tokens
from zvmsdk.sdkwsgi import util
from zvmsdk import utils
from zvmsdk.sdkwsgi import validation
from zvmsdk.sdkwsgi.schemas import image
from zvmsdk.sdkwsgi.schemas import host


_HOSTACTION = None
CONF = config.CONF
LOG = log.LOG


class HostAction(object):

    def __init__(self):
        self.client = connector.ZVMConnector(connection_type='socket',
                                             ip_addr=CONF.sdkserver.bind_addr,
                                             port=CONF.sdkserver.bind_port)

    def get_info(self):
        info = self.client.send_request('host_get_info')
        return info

    def host_get_pcif_list(self):
        info = self.client.send_request('host_get_pcif_list')
        return info

    def get_guest_list(self):
        info = self.client.send_request('host_get_guest_list')
        return info

    @validation.query_schema(image.diskpool)
    def get_diskpool_volumes(self, req, poolname):
        info = self.client.send_request('host_get_diskpool_volumes',
                                        disk_pool=poolname)
        return info

    @validation.query_schema(host.volume)
    def get_volume_info(self, req, volumename):
        info = self.client.send_request('host_get_volume_info',
                                        volume=volumename)
        return info

    @validation.query_schema(image.diskpool)
    def diskpool_get_info(self, req, poolname, details):
        info = self.client.send_request('host_diskpool_get_info',
                                        disk_pool=poolname, details=details)
        return info

    def get_ssi_info(self):
        info = self.client.send_request('host_get_ssi_info')
        return info

    @validation.query_schema(host.events)
    def get_events(self, req, since, timeout):
        # since/timeout are validated as non-negative integers by the schema
        since = int(since) if since is not None else None
        info = self.client.send_request('host_get_events',
                                        since=since, timeout=int(timeout))
        return info


def get_action():
    global _HOSTACTION
    if _HOSTACTION is None:
        _HOSTACTION = HostAction()
    return _HOSTACTION


@util.SdkWsgify
@tokens.validate
def host_get_info(req):

    def _host_get_info():
        action = get_action()
        return action.get_info()

    info = _host_get_info()
    info_json = json.dumps(info)
    req.response.status = util.get_http_code_from_sdk_return(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_pcif_list(req):

    def _host_get_pcif_list():
        action = get_action()
        return action.host_get_pcif_list()

    info = _host_get_pcif_list()
    info_json = json.dumps(info)
    req.response.status = util.get_http_code_from_sdk_return(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_guest_list(req):

    def _host_get_guest_list():
        action = get_action()
        return action.get_guest_list()

    info = _host_get_guest_list()
    info_json = json.dumps(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    req.response.status = util.get_http_code_from_sdk_return(info)
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_diskpool_volumes(req):

    def _host_get_diskpool_volumes(req, poolname):
        action = get_action()
        return action.get_diskpool_volumes(req, poolname)

    poolname = None
    if 'poolname' in req.GET:
        poolname = req.GET['poolname']
    info = _host_get_diskpool_volumes(req, poolname)
    info_json = json.dumps(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    req.response.status = util.get_http_code_from_sdk_return(info)
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_volume_info(req):

    def _host_get_volume_info(req, volumename):
        action = get_action()
        return action.get_volume_info(req, volumename)

    volumename = None
    if 'volumename' in req.GET:
        volumename = req.GET['volumename']
    info = _host_get_volume_info(req, volumename)
    info_json = json.dumps(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    req.response.status = util.get_http_code_from_sdk_return(info)
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_disk_info(req):

    def _host_get_disk_info(req, poolname, details):
        action = get_action()
        return action.diskpool_get_info(req, poolname, details)

    poolname = None
    if 'poolname' in req.GET:
        poolname = req.GET['poolname']
    details = 'False'
    if 'details' in req.GET:
        details = req.GET['details']
    if details.lower() == 'true':
        details = True
    else:
        details = False
    info = _host_get_disk_info(req, poolname, details)
    info_json = json.dumps(info)
    req.response.status = util.get_http_code_from_sdk_return(info,
        additional_handler=util.handle_not_found)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_ssi_info(req):

    def _host_get_ssi_info():
        action = get_action()
        return action.get_ssi_info()

    info = _host_get_ssi_info()
    info_json = json.dumps(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    req.response.status = util.get_http_code_from_sdk_return(info)
    return req.response


@util.SdkWsgify
@tokens.validate
def host_get_events(req):

    def _host_get_events(req, since, timeout):
        action = get_action()
        return action.get_events(req, since, timeout)

    since = req.GET.get('since')
    timeout = req.GET.get('timeout', 0)
    info = _host_get_events(req, since, timeout)
    info_json = json.dumps(info)
    req.response.body = utils.to_utf8(info_json)
    req.response.content_type = 'application/json'
    req.response.status = util.get_http_code_from_sdk_return(info)
    return req.response
