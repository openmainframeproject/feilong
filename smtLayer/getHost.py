#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# GetHost functions for Systems Management Ultra Thin Layer
#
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

import json
import os
import subprocess
import threading
import time

from smtLayer import generalUtils
from smtLayer import msgs
from smtLayer.vmcpHandler import VMCPHandler
from smtLayer.vmUtils import invokeSMCLI

from zvmsdk import config
from datetime import datetime

modId = 'GHO'
version = "1.0.0"
# maximum I knew is 60019, so make it double
maximumCyl = 130000
# Reuse QUERY ALLOC results, including failures, for this many seconds
# when monitor.cache_interval cannot be read (its default).  No
# background refresh.
_DEFAULT_ALLOC_CACHE_SECONDS = 300
_alloc_cache_lock = threading.Lock()
_alloc_cache = {"expires": 0.0, "page": None, "spool": None}

"""
List of subfunction handlers.
Each subfunction contains a list that has:
  Readable name of the routine that handles the subfunction,
  Code for the function call.
"""
subfuncHandler = {
    'DISKPOOLNAMES': ['help', lambda rh: getDiskPoolNames(rh)],
    'DISKPOOLVOLUMES': ['help', lambda rh: getDiskPoolVolumes(rh)],
    'VOLUMEINFO': ['help', lambda rh: getVolumeInfo(rh)],
    'DISKPOOLSPACE': ['help', lambda rh: getDiskPoolSpace(rh)],
    'FCPDEVICES': ['help', lambda rh: getFcpDevices(rh)],
    'GENERAL': ['help', lambda rh: getGeneralInfo(rh)],
    'HELP': ['help', lambda rh: help(rh)],
    'VERSION': ['getVersion', lambda rh: getVersion(rh)],
    }

"""
List of positional operands based on subfunction.
Each subfunction contains a list which has a dictionary with the following
information for the positional operands:
  - Human readable name of the operand,
  - Property in the parms dictionary to hold the value,
  - Is it required (True) or optional (False),
  - Type of data (1: int, 2: string).
"""
posOpsList = {
    'DISKPOOLSPACE': [
                          ['Disk Pool Name', 'poolName', False, 2],
                          ['Detail info required', 'details', False, 2]
                     ],
    'DISKPOOLVOLUMES': [
                          ['Disk Pool Name', 'poolName', False, 2]
                     ]
    }

"""
List of additional operands/options supported by the various subfunctions.
The dictionary followng the subfunction name uses the keyword from the
command as a key.  Each keyword has a dictionary that lists:
  - the related parms item that stores the value,
  - how many values follow the keyword, and
  - the type of data for those values (1: int, 2: string)
"""
keyOpsList = {
    'DISKPOOLNAMES': {'--showparms': ['showParms', 0, 0]},
    'DISKPOOLSPACE': {'--showparms': ['showParms', 0, 0]},
    'VOLUMEINFO': {'--showparms': ['showParms', 0, 0]},
    'FCPDEVICES': {'--showparms': ['showParms', 0, 0]},
    'GENERAL': {'--showparms': ['showParms', 0, 0]},
    'HELP': {'--showparms': ['showParms', 0, 0]},
    'VERSION': {'--showparms': ['showParms', 0, 0]},
    }


def doIt(rh):
    """
    Perform the requested function by invoking the subfunction handler.

    Input:
       Request Handle

    Output:
       Request Handle updated with parsed input.
       Return code - 0: ok, non-zero: error
    """

    rh.printSysLog("Enter getHost.doIt")

    # Show the invocation parameters, if requested.
    if 'showParms' in rh.parms and rh.parms['showParms'] is True:
        rh.printLn("N", "Invocation parameters: ")
        rh.printLn("N", "  Routine: getHost." +
            str(subfuncHandler[rh.subfunction][0]) + "(rh)")
        rh.printLn("N", "  function: " + rh.function)
        rh.printLn("N", "  userid: " + rh.userid)
        rh.printLn("N", "  subfunction: " + rh.subfunction)
        rh.printLn("N", "  parms{}: ")
        for key in rh.parms:
            if key != 'showParms':
                rh.printLn("N", "    " + key + ": " + str(rh.parms[key]))
        rh.printLn("N", " ")

    # Call the subfunction handler
    subfuncHandler[rh.subfunction][1](rh)

    rh.printSysLog("Exit getHost.doIt, rc: " + str(rh.results['overallRC']))
    return rh.results['overallRC']


def getDiskPoolNames(rh):
    """
    Obtain the list of disk pools known to the directory manager.

    Input:
       Request Handle with the following properties:
          function    - 'GETHOST'
          subfunction - 'DISKPOOLNAMES'

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """

    rh.printSysLog("Enter getHost.getDiskPoolNames")

    parms = ["-q", "1", "-e", "3", "-T", "dummy"]
    results = invokeSMCLI(rh, "Image_Volume_Space_Query_DM", parms)
    if results['overallRC'] == 0:
        for line in results['response'].splitlines():
            poolName = line.partition(' ')[0]
            rh.printLn("N", poolName)
    else:
        # SMAPI API failed.
        rh.printLn("ES", results['response'])
        rh.updateResults(results)    # Use results from invokeSMCLI

    rh.printSysLog("Exit getHost.getDiskPoolNames, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def getDiskPoolVolumes(rh):
    """
    Obtain the list of volumes for the disk_pools on the hypervisor.

    Input:
       Request Handle with the following properties:
          function    - 'GETHOST'
          subfunction - 'DISKPOOLVOLUMES'

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """
    rh.printSysLog("Enter getHost.getDiskPoolVolumes")

    if 'poolName' not in rh.parms:
        poolNames = ["*"]
    else:
        if isinstance(rh.parms['poolName'], list):
            poolNames = rh.parms['poolName']
        else:
            poolNames = [rh.parms['poolName']]

    parms = ["-q", "1", "-e", "3", "-T", "dummy", "-n", " ".join(poolNames)]
    results = invokeSMCLI(rh, "Image_Volume_Space_Query_DM", parms)
    if results['overallRC'] == 0:
        for line in results['response'].splitlines():
            poolVolumes = line.strip().split()
            poolVolumes.pop(0)
            poolVolumes = ' '.join(poolVolumes)
            # Create output string
            outstr = 'Diskpool Volumes:' + poolVolumes
            rh.printLn("N", outstr)
    else:
        # SMAPI API failed.
        rh.printLn("ES", results['response'])
        rh.updateResults(results)    # Use results from invokeSMCLI

    rh.printSysLog("Exit getHost.getDiskPoolVolumes, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def getVolumeInfo(rh):
    """
    Obtain the description info of the volume on the hypervisor.

    Input:
       Request Handle with the following properties:
          function    - 'GETHOST'
          subfunction - 'VOLUMEINFO'

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """
    rh.printSysLog("Enter getHost.getVolumeInfo")

    if 'volumeName' not in rh.parms:
        volumeName = ["*"]
    else:
        if isinstance(rh.parms['volumeName'], list):
            volumeName = rh.parms['volumeName']
        else:
            volumeName = [rh.parms['volumeName']]

    parms = ["-q", "1", "-e", "1", "-T", "dummy", "-n", " ".join(volumeName)]
    results = invokeSMCLI(rh, "Image_Volume_Space_Query_DM", parms)
    if results['overallRC'] == 0:
        for line in results['response'].splitlines():
            volumeInfo = line.strip().split()
            volumeName = volumeInfo[0]
            volumeType = volumeInfo[1]
            volumeSize = volumeInfo[2]
            # Create output string
            outstr1 = 'volume_name:' + volumeName
            outstr2 = 'volume_type:' + volumeType
            outstr3 = 'volume_size:' + volumeSize
            rh.printLn("N", outstr1)
            rh.printLn("N", outstr2)
            rh.printLn("N", outstr3)
    else:
        # SMAPI API failed.
        rh.printLn("ES", results['response'])
        rh.updateResults(results)    # Use results from invokeSMCLI

    rh.printSysLog("Exit getHost.getVolumeInfo, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def _getDiskSize(parts):
    size = 0

    if parts[1][:4] == "3390":
        size = int(parts[3]) * 737280
    elif parts[1][:4] == "9336":
        size = int(parts[3]) * 512
    else:
        # now we don't know the type, it might be caused
        # by SMAPI layer and we got a ??? type
        # then let's guess the type if > maximumCyl
        # then think it's a 9336, otherwise, take as 3390
        if int(parts[3]) > maximumCyl:
            size = int(parts[3]) * 512
        else:
            size = int(parts[3]) * 737280

    return size


def getDiskPoolSpace(rh):
    """
    Obtain disk pool space information for all or a specific disk pool.

    Input:
       Request Handle with the following properties:
          function            - 'GETHOST'
          subfunction         - 'DISKPOOLSPACE'
          parms['poolName']   - Name of the disk pool. Optional,
                                if not present then information for all
                                disk pools is obtained.

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """

    rh.printSysLog("Enter getHost.getDiskPoolSpace")

    if 'poolName' not in rh.parms:
        poolNames = ["*"]
    else:
        if isinstance(rh.parms['poolName'], list):
            poolNames = rh.parms['poolName']
        else:
            poolNames = [rh.parms['poolName']]
    details = False
    if 'details' in rh.parms:
        if rh.parms['details'].lower() == 'true':
            details = True

    if not details:
        getDiskPoolSpaceUsage(rh, poolNames)
    else:
        getDiskPoolRangeSpace(rh, poolNames)


def getDiskPoolRangeSpace(rh, poolNames):
    results = {'overallRC': 0}
    parms = [
        "-q", "2",
        "-e", "3",
        "-T", "DUMMY",
        "-n", " ".join(poolNames)]

    results = invokeSMCLI(rh, "Image_Volume_Space_Query_DM", parms)
    if results['overallRC'] == 0:
        if not results['response']:
            # No pool information found.
            msg = msgs.msg['0402'][1] % (modId, " ".join(poolNames))
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0402'][0])
        else:
            # Print the response
            rh.printLn("N", results['response'])
    else:
        # SMAPI API failed.
        rh.printLn("ES", results['response'])
        rh.updateResults(results)    # Use results from invokeSMCLI
    rh.printSysLog("Exit getHost.getDiskPoolSpace, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def getDiskPoolSpaceUsage(rh, poolNames):
    results = {'overallRC': 0}
    # Loop thru each pool getting total.  Do it for query 2 & 3
    totals = {}
    for qType in ["2", "3"]:
        parms = [
            "-q", qType,
            "-e", "3",
            "-T", "DUMMY",
            "-n", " ".join(poolNames)]

        results = invokeSMCLI(rh, "Image_Volume_Space_Query_DM", parms)
        if results['overallRC'] == 0:
            for line in results['response'].splitlines():
                parts = line.split()
                if len(parts) == 9:
                    poolName = parts[7]
                else:
                    poolName = parts[4]
                if poolName not in totals:
                    totals[poolName] = {"2": 0., "3": 0.}

                totals[poolName][qType] += _getDiskSize(parts)
        else:
            # SMAPI API failed.
            rh.printLn("ES", results['response'])
            rh.updateResults(results)    # Use results from invokeSMCLI
            break

    if results['overallRC'] == 0:
        if len(totals) == 0:
            # No pool information found.
            msg = msgs.msg['0402'][1] % (modId, " ".join(poolNames))
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0402'][0])
        else:
            # Produce a summary for each pool
            for poolName in sorted(totals):
                total = totals[poolName]["2"] + totals[poolName]["3"]
                rh.printLn("N", poolName + " Total: " +
                    generalUtils.cvtToMag(rh, total))
                rh.printLn("N", poolName + " Used: " +
                    generalUtils.cvtToMag(rh, totals[poolName]["3"]))
                rh.printLn("N", poolName + " Free: " +
                    generalUtils.cvtToMag(rh, totals[poolName]["2"]))

    rh.printSysLog("Exit getHost.getDiskPoolSpace, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def getFcpDevices(rh):
    """
    Lists the FCP device channels that are active, free, or offline.

    Input:
       Request Handle with the following properties:
          function    - 'GETHOST'
          subfunction - 'FCPDEVICES'

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """

    rh.printSysLog("Enter getHost.getFcpDevices")

    if not config.CONF.zvm.use_smapi:
        results = VMCPHandler(rh).query_fcp_formatted()
    else:
        parms = ["-T", "dummy"]
        results = invokeSMCLI(rh, "System_WWPN_Query", parms)

    if results['overallRC'] == 0:
        rh.printLn("N", results['response'])
    else:
        # SMAPI API failed.
        rh.printLn("ES", results['response'])
        rh.updateResults(results)    # Use results from invokeSMCLI

    rh.printSysLog("Exit getHost.getFcpDevices, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def getCPUCount(rh):
    """
    Obtain general information about the host.

    Input:
       Request Handle

    Output:
       Request Handle updated with the results.
       Return code - not 0: ok
       Return code - 0,0: problem getting some info by System_Processor_Query
    """

    rh.printSysLog("Enter getHost.lparCPUCount")
    rh.results['overallRC'] = 0

    # LPAR CPUs total and used is not support mixed CP + IFL
    # So get cpu num from System_Processor_Query
    # to override LPAR CPUs total and used
    cpu_total = 0
    cpu_use = 0

    if not config.CONF.zvm.use_smapi:
        cpu_total, cpu_use = VMCPHandler(rh).get_cpu_count()
    else:
        parms = []
        results = invokeSMCLI(rh, "System_Processor_Query", parms)
        if results['overallRC'] == 0:
            flag = 0
            for line in results['response'].splitlines():
                line_value = line.partition(' ')[2]
                if not line_value.strip():
                    continue
                else:
                    type_row = line_value.split(' ')
                    if len(type_row) > 1:
                        type_row = line_value.split(' ')[1]
                        if type_row == 'TYPE':
                            flag = 1
                        if flag == 1:
                            status_row = line_value.split(' ')[0]
                            if (status_row.find('MASTER') != -1 or
                                status_row == 'ALTERNATE' or
                                status_row == 'PARKED'):
                                cpu_use = cpu_use + 1
                            if (type_row == 'CP' or type_row == 'IFL'):
                                cpu_total = cpu_total + 1

    return cpu_total, cpu_use


def getGeneralInfo(rh):
    """
    Obtain general information about the host.

    Input:
       Request Handle with the following properties:
          function    - 'GETHOST'
          subfunction - 'GENERAL'

    Output:
       Request Handle updated with the results.
       Return code - 0: ok
       Return code - 4: problem getting some info
    """

    rh.printSysLog("Enter getHost.getGeneralInfo")
    handler = VMCPHandler(rh)

    # Get host using VMCP
    rh.results['overallRC'] = 0
    cmd = ["sudo", "/sbin/vmcp", "query userid"]
    strCmd = ' '.join(cmd)
    rh.printSysLog("Invoking: " + strCmd)
    try:
        host = subprocess.check_output(
            cmd,
            close_fds=True,
            stderr=subprocess.STDOUT)
        host = bytes.decode(host)
        userid = host.split()[0]
        host = host.split()[2]
    except subprocess.CalledProcessError as e:
        msg = msgs.msg['0405'][1] % (modId, "Hypervisor Name",
                                     strCmd, e.output)
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])
        host = "no info"
    except Exception as e:
        # All other exceptions.
        rh.printLn("ES", msgs.msg['0421'][1] % (modId, strCmd,
            type(e).__name__, str(e)))
        rh.updateResults(msgs.msg['0421'][0])
        host = "no info"

    # Get a bunch of info from /proc/sysinfo
    lparCpuTotal = "no info"
    lparCpuUsed = "no info"
    cecModel = "no info"
    cecVendor = "no info"
    hvInfo = "no info"
    with open('/proc/sysinfo', 'r') as myFile:
        for num, line in enumerate(myFile, 1):
            # Get total physical CPU in this LPAR
            if "LPAR CPUs Total" in line:
                lparCpuTotal = line.split()[3]
            # Get used physical CPU in this LPAR
            if "LPAR CPUs Configured" in line:
                lparCpuUsed = line.split()[3]
            # Get CEC model
            if "Type:" in line:
                cecModel = line.split()[1]
            # Get vendor of CEC
            if "Manufacturer:" in line:
                cecVendor = line.split()[1]
            # Get hypervisor type and version
            if "VM00 Control Program" in line:
                hvInfo = line.split()[3] + " " + line.split()[4]
    # update cpu number from getCPUCount by call API System_Processor_Query
    cpu_total = 0
    cpu_used = 0
    cpu_total, cpu_used = getCPUCount(rh)
    if (cpu_total != 0):
        lparCpuTotal = str(cpu_total)
    if (cpu_used != 0):
        lparCpuUsed = str(cpu_used)
    if lparCpuTotal == "no info":
        msg = msgs.msg['0405'][1] % (modId, "LPAR CPUs Total",
                                     "cat /proc/sysinfo", "not found")
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])
    if lparCpuUsed == "no info":
        msg = msgs.msg['0405'][1] % (modId, "LPAR CPUs Configured",
                                     "cat /proc/sysinfo", "not found")
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])
    if cecModel == "no info":
        msg = msgs.msg['0405'][1] % (modId, "Type:",
                                     "cat /proc/sysinfo", "not found")
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])
    if cecVendor == "no info":
        msg = msgs.msg['0405'][1] % (modId, "Manufacturer:",
                                     "cat /proc/sysinfo", "not found")
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])
    if hvInfo == "no info":
        msg = msgs.msg['0405'][1] % (modId, "VM00 Control Program",
                                     "cat /proc/sysinfo", "not found")
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0405'][0])

    # Get processor architecture
    arch = str(os.uname()[4])

    # Get LPAR memory total & offline
    parm = ["-T", "dummy", "-k", "STORAGE="]

    lparMemTotal = "no info"
    lparMemStandby = "no info"
    ipl = ""

    if not config.CONF.zvm.use_smapi:
        # Use VMCP to query CP level (IPL time) and storage totals.
        ipl = handler.query_cplevel()
        storage = handler.query_storage()
        lparMemTotal = storage["lparMemTotal"]
        lparMemStandby = storage["lparMemStandby"]

    else:
        ipl_data = {}
        results = invokeSMCLI(rh, "System_Information_Query", parm)
        if results['overallRC'] == 0:
            for line in results['response'].splitlines():
                if "STORAGE=" in line:
                    lparMemOnline = line.split()[0]
                    # Changed from 4 to 3. line.split()[3] -> STANDBY=0, line.split()[4] -> RESERVED=0
                    lparMemStandby = line.split()[3]
                    lparMemTotal = lparMemOnline.split("=")[2]
                    lparMemStandby = lparMemStandby.split("=")[1]

                # Checks the ipl data
                if "IPL_TIME=" in line:
                    ipl_time_line = line.split()[5]
                    ipl_data['IPL_TIME'] = ipl_time_line.split("=")[1]
                    ipl_date_line = line.split()[6]
                    ipl_data['IPL_DATE'] = ipl_date_line.split("=")[1]
                    date_obj = datetime.strptime(ipl_data['IPL_DATE'], "%Y-%m-%d")
                    ipl_data['IPL_DATE'] = date_obj.strftime("%m/%d/%y")
                    ipl_timezone_line = line.split()[7]
                    ipl_data['IPL_TIME_ZONE'] = ipl_timezone_line.split("=")[1]
                    ipl = f"IPL at {ipl_data['IPL_DATE']} {ipl_data['IPL_TIME']} {ipl_data['IPL_TIME_ZONE']}"
        else:
            # SMAPI API failed, so we put out messages
            # 300 and 405 for consistency
            rh.printLn("ES", results['response'])
            rh.updateResults(results)    # Use results from invokeSMCLI
            msg = msgs.msg['0405'][1] % (modId, "LPAR memory",
                "(see message 300)", results['response'])
            rh.printLn("ES", msg)

    # Get LPAR memory in use

    lparMemUsed = "no info"
    if not config.CONF.zvm.use_smapi:
        handler = VMCPHandler(rh)
        results = handler.query_image_performance()

    else:
        # Get LPAR memory in use
        parm = ["-T", "dummy", "-k", "detailed_cpu=show=no"]
        results = invokeSMCLI(rh, "System_Performance_Information_Query", parm)

    if results['overallRC'] == 0:
        for line in results['response'].splitlines():
            if "MEMORY_IN_USE=" in line:
                lparMemUsed = line.split("=")[1]
                lparMemUsed = generalUtils.getSizeFromPage(rh, lparMemUsed)
    else:
        if config.CONF.zvm.bypass_smapiout:
            # we bypass the check of SMAPIOUT and use 0G directly
            # This currently used for test when SMAPIOUT is not ready
            lparMemUsed = '0G'
        else:
            # SMAPI API failed, so we put out messages
            # 300 and 405 for consistency
            rh.printLn("ES", results['response'])
            rh.updateResults(results)    # Use results from invokeSMCLI
            msg = msgs.msg['0405'][1] % (modId, "LPAR memory in use",
                "(see message 300)", results['response'])
            rh.printLn("ES", msg)

    # Paging and spool allocation are collected only on the vmcp path,
    # and only as part of this host-info request.  A missing class D
    # privilege leaves the fields out; it does not fail the request.
    # Results are reused for [monitor] cache_interval, like the other
    # monitor data, so repeated calls do not issue a CP command every time.
    page_alloc = None
    spool_alloc = None
    if not config.CONF.zvm.use_smapi:
        page_alloc, spool_alloc = _cached_alloc(handler)

    # Create output string
    outstr = "ZCC USERID: " + userid
    outstr += "\nz/VM Host: " + host
    outstr += "\nArchitecture: " + arch
    outstr += "\nCEC Vendor: " + cecVendor
    outstr += "\nCEC Model: " + cecModel
    outstr += "\nHypervisor OS: " + hvInfo
    outstr += "\nHypervisor Name: " + host
    outstr += "\nLPAR CPU Total: " + lparCpuTotal
    outstr += "\nLPAR CPU Used: " + lparCpuUsed
    outstr += "\nLPAR Memory Total: " + lparMemTotal
    outstr += "\nLPAR Memory Offline: " + lparMemStandby
    outstr += "\nLPAR Memory Used: " + lparMemUsed
    outstr += "\nIPL Time: " + ipl
    outstr += _alloc_output(page_alloc, "Paging")
    outstr += _alloc_output(spool_alloc, "Spool")

    rh.printLn("N", outstr)
    rh.printSysLog("Exit getHost.getGeneralInfo, rc: " +
                   str(rh.results['overallRC']))
    return rh.results['overallRC']


def _alloc_cache_ttl():
    """Seconds to reuse QUERY ALLOC results.  0 disables the cache.

    Paging and spool allocation are monitor data, so they share
    [monitor] cache_interval with the guest inspect cache.  As for that
    cache, a value of 0 or less disables caching.
    """
    try:
        ttl = int(config.CONF.monitor['cache_interval'])
    except (KeyError, TypeError, ValueError):
        ttl = _DEFAULT_ALLOC_CACHE_SECONDS
    if ttl < 0:
        return 0
    return ttl


def _clear_alloc_cache():
    """Drop the in-process QUERY ALLOC cache.  Used by unit tests."""
    with _alloc_cache_lock:
        _alloc_cache["expires"] = 0.0
        _alloc_cache["page"] = None
        _alloc_cache["spool"] = None


def _cached_alloc(handler):
    """Return paging and spool allocation, reusing the last sample.

    The lock covers the CP commands as well as the cache update, so
    overlapping host-info calls share one pair of vmcp invocations.
    A failure (None) is cached for the same TTL.  There is no
    background thread.
    """
    ttl = _alloc_cache_ttl()
    with _alloc_cache_lock:
        now = time.monotonic()
        if ttl > 0 and now < _alloc_cache["expires"]:
            return _alloc_cache["page"], _alloc_cache["spool"]
        page = handler.query_alloc_page()
        spool = handler.query_alloc_spool()
        if ttl > 0:
            _alloc_cache["page"] = page
            _alloc_cache["spool"] = spool
            _alloc_cache["expires"] = time.monotonic() + ttl
        return page, spool


def _alloc_output(alloc, label):
    """Format one QUERY ALLOC result as getHost keyword lines.

    Returns "" when alloc is missing or not a dict.  Does not raise.
    """
    if not isinstance(alloc, dict):
        return ""
    try:
        lines = []
        for key, suffix in (
                ("total", " Total: "),
                ("used", " Used: "),
                ("available", " Available: "),
                ("percent_used", " Percent Used: ")):
            value = alloc.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                lines.append(label + suffix + str(value))
        volumes = alloc.get("volumes")
        if isinstance(volumes, list):
            try:
                encoded = json.dumps(volumes, separators=(',', ':'))
            except (TypeError, ValueError):
                encoded = "[]"
            lines.append(label + " Volumes: " + encoded)
        if not lines:
            return ""
        return "\n" + "\n".join(lines)
    except Exception:
        return ""


def getVersion(rh):
    """
    Get the version of this function.

    Input:
       Request Handle

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """

    rh.printLn("N", "Version: " + version)
    return 0


def help(rh):
    """
    Produce help output specifically for GetHost functions.

    Input:
       Request Handle

    Output:
       Request Handle updated with the results.
       Return code - 0: ok, non-zero: error
    """

    showInvLines(rh)
    showOperandLines(rh)
    return 0


def parseCmdline(rh):
    """
    Parse the request command input.

    Input:
       Request Handle

    Output:
       Request Handle updated with parsed input.
       Return code - 0: ok, non-zero: error
    """

    rh.printSysLog("Enter getHost.parseCmdline")

    rh.userid = ''

    if rh.totalParms >= 2:
        rh.subfunction = rh.request[1].upper()

    # Verify the subfunction is valid.
    if rh.subfunction not in subfuncHandler:
        # Subfunction is missing.
        subList = ', '.join(sorted(subfuncHandler.keys()))
        msg = msgs.msg['0011'][1] % (modId, subList)
        rh.printLn("ES", msg)
        rh.updateResults(msgs.msg['0011'][0])

    # Parse the rest of the command line.
    if rh.results['overallRC'] == 0:
        rh.argPos = 2               # Begin Parsing at 3rd operand
        generalUtils.parseCmdline(rh, posOpsList, keyOpsList)

    rh.printSysLog("Exit getHost.parseCmdLine, rc: " +
        str(rh.results['overallRC']))
    return rh.results['overallRC']


def showInvLines(rh):
    """
    Produce help output related to command synopsis

    Input:
       Request Handle
    """

    if rh.subfunction != '':
        rh.printLn("N", "Usage:")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost " +
        "diskpoolnames")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost " +
        "diskpoolspace <poolName>")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost fcpdevices")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost general")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost help")
    rh.printLn("N", "  python " + rh.cmdName + " GetHost version")
    return


def showOperandLines(rh):
    """
    Produce help output related to operands.

    Input:
       Request Handle
    """

    if rh.function == 'HELP':
        rh.printLn("N", "  For the GetHost function:")
    else:
        rh.printLn("N", "Sub-Functions(s):")
    rh.printLn("N", "      diskpoolnames - " +
        "Returns the names of the directory manager disk pools.")
    rh.printLn("N", "      diskpoolspace - " +
        "Returns disk pool size information.")
    rh.printLn("N", "      fcpdevices    - " +
        "Lists the FCP device channels that are active, free, or")
    rh.printLn("N", "                      offline.")
    rh.printLn("N", "      general       - " +
        "Returns the general information related to the z/VM")
    rh.printLn("N", "                      hypervisor environment.")
    rh.printLn("N", "      help          - Returns this help information.")
    rh.printLn("N", "      version       - Show the version of this function")
    if rh.subfunction != '':
        rh.printLn("N", "Operand(s):")
    rh.printLn("N", "      <poolName>    - Name of the disk pool.")

    return
