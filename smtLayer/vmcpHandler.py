#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# VMCP command handler for Systems Management Ultra Thin Layer
#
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

import re
import subprocess

from smtLayer import msgs
from smtLayer import vmUtils
from zvmsdk import exception
from zvmsdk import log

modId = 'VCP'
version = "1.0.0"

# CP messages meaning the guest is not logged on (same set that
# vmUtils.isLoggedOn uses).  For a logoff this is the desired end state.
NOT_LOGGED_ON_PATTERN = r'^HCP\w\w\w(045E|361E)'
ALREADY_LOGGED_ON_PATTERN = r'HCP\w*054E'
# CP message meaning the device is not attached.  Detach tolerates it, so
# detaching a device that does not exist succeeds silently.
NOT_ATTACHED_PATTERN = r'HCP\w*040E'

# CP messages indicating that a virtual NIC does not exist on the target guest.
NIC_NOT_FOUND_PATTERN = r'HCP\w{3}2836E'

# CP reply of QUERY VSWITCH ALL DETAILS USERID when the logged-on guest has
# no NIC coupled to any vswitch: "HCPSWQ2836E USERID was not found."
# (captured after uncoupling the guest's only NIC).  Not the same
# message as the QUERY NIC reply above, although the regex is identical.
# "USERID was not found" would also be the reply for a guest that is not
# logged on, but SMTClient calls _is_active() before using this handler, so
# here it means that the guest has no adapter on any vswitch.
NO_VSWITCH_ADAPTER_PATTERN = r'HCP\w{3}2836E'


class VMCPHandler:

    def __init__(self, rh):
        """
        Initialise the handler with a Request Handle.

        Input:
           rh - smtLayer ReqHandle instance
        """
        self._rh = rh

    def _run(self, vmcp_args, tolerated=None, output=False, timeout=None):
        """
        Execute one vmcp sub-command.

        Builds the full command as:
            sudo /sbin/vmcp <vmcp_args[0]> <vmcp_args[1]> ...

        Input:
           vmcp_args - list of str tokens that follow '/sbin/vmcp',
                       e.g. ["query", "userid"]
           tolerated - optional regex (str).  If the command fails and its
                       output matches, the failure is tolerated: nothing is
                       recorded in the request results and overallRC is 0.
           timeout   - optional seconds.  Passed to check_output only when
                       set, so existing callers keep the previous behavior.
                       A timeout is a failure recorded in the request
                       results, like any other failure; an optional caller
                       such as _run_optional restores the results.

        Output:
           dict with keys:
             response   - decoded stdout string; empty string on failure
                          (the command output for a tolerated failure)
             overallRC  - 0 on success, non-zero on failure
        """
        rh = self._rh
        cmd = ["sudo", "/sbin/vmcp"] + vmcp_args
        strCmd = ' '.join(cmd)
        rh.printSysLog("Invoking: " + strCmd)
        try:
            run_kwargs = {"close_fds": True, "stderr": subprocess.STDOUT}
            if timeout is not None:
                run_kwargs["timeout"] = timeout
            raw = subprocess.check_output(cmd, **run_kwargs)
            return {"response": bytes.decode(raw, errors='replace'),
                    "overallRC": 0}
        except subprocess.TimeoutExpired as e:
            err_text = (bytes.decode(e.output, errors='replace')
                        if e.output else "Command timed out after %s seconds" % timeout)
            msg = msgs.msg['0421'][1] % (
                modId, strCmd, type(e).__name__, str(e))
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0421'][0])
            result = {"response": "", "overallRC": 1}
            if output:
                result["output"] = err_text
            return result
        except subprocess.CalledProcessError as e:
            err_text = (bytes.decode(e.output, errors='replace')
                        if e.output else "")
            if tolerated and err_text and re.search(
                    tolerated, err_text, re.MULTILINE):
                rh.printSysLog("Tolerated failure of: " + strCmd)
                return {"response": err_text, "overallRC": 0}
            msg = msgs.msg['0405'][1] % (
                modId, strCmd, strCmd, err_text)
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0405'][0])
            result = {"response": "", "overallRC": e.returncode}
            if output:
                result["output"] = err_text
            return result
        except Exception as e:
            rh.printLn("ES", msgs.msg['0421'][1] % (
                modId, strCmd, type(e).__name__, str(e)))
            rh.updateResults(msgs.msg['0421'][0])
            return {"response": "", "overallRC": 1}

    def _run_for(self, userid, cp_cmd):
        """
        Execute a vmcp "FOR <userid> CMD <cp_cmd>" call.

        Equivalent command:
            sudo /sbin/vmcp "FOR <userid> CMD <cp_cmd>"

        Input:
           userid  - target z/VM guest userid, e.g. "KUNA0006"
           cp_cmd  - CP command string, e.g. "DEFINE NIC 0600 TYPE QDIO"

        Output:
           dict with keys:
             response   - decoded stdout/stderr string
             overallRC  - 0 on success, non-zero on failure
        """
        rh = self._rh
        vmcp_args = "FOR %s CMD %s" % (userid, cp_cmd)
        strCmd = 'sudo /sbin/vmcp "%s"' % vmcp_args
        rh.printSysLog("Invoking: " + strCmd)
        try:
            raw = subprocess.check_output(
                ['sudo', '/sbin/vmcp', vmcp_args],
                close_fds=True,
                stderr=subprocess.STDOUT)
            return {
                'response': bytes.decode(raw, errors='replace'),
                'overallRC': 0,
                'rc': 0, 'rs': 0, 'errno': 0,
                'strError': ''
            }
        except subprocess.CalledProcessError as e:
            err_out = (bytes.decode(e.output, errors='replace')
                       if isinstance(e.output, bytes) else (e.output or ''))
            msg = msgs.msg['0405'][1] % (
                modId, strCmd, strCmd, err_out)
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0405'][0])
            return {
                'response': err_out,
                'overallRC': e.returncode,
                'rc': e.returncode, 'rs': 0, 'errno': 0,
                'strError': err_out
            }
        except Exception as e:
            rh.printLn("ES", msgs.msg['0421'][1] % (
                modId, strCmd, type(e).__name__, str(e)))
            rh.updateResults(msgs.msg['0421'][0])
            return {
                'response': '',
                'overallRC': 1,
                'rc': 1, 'rs': 0, 'errno': 0,
                'strError': str(e)
            }

    def attach_pcif(self, pcif, userid):
        """
        Attach a PCI function to a virtual machine
        via 'vmcp attach pcif <pcif> to <userid> as <pcif>'.

        Input:
           pcif   - PCI function device number, e.g. "00000112"
           userid - target virtual machine
        Output:
           0 on success, non-zero on failure (also recorded in rh.results).
        """
        return self._run(["attach", "pcif", pcif, "to", userid,
                          "as", pcif])["overallRC"]

    def detach_pcif(self, pcif, userid):
        """
        Detach a PCI function from a virtual machine
        via 'vmcp FOR <userid> CMD DETACH PCIF <pcif>'.

        Input:
           pcif   - PCI function device number, e.g. "00000112"
           userid - target virtual machine
        Output:
           0 on success or if the function is already detached (HCP040E),
           non-zero on failure (also recorded in rh.results).
        """
        return self._run(["FOR", userid, "CMD", "DETACH", "PCIF", pcif],
                         tolerated=NOT_ATTACHED_PATTERN)["overallRC"]

    def query_pcif(self):
        """
        Query PCI function (PCIF) information via 'vmcp q pcif'.
        Output:
           list of dicts, one per PCIF line.  Each dict contains:
             'pcif'   - PCI function device number, e.g. "00000110"
             'status' - "ATTACHED" or "FREE"
             'userid' - owning virtual machine (ATTACHED only), e.g. "MALR003F";
                        empty string when FREE
             'state'  - "ENABLED" or "DISABLED"
             'type'   - network type, e.g. "NETH"
           Raises exception.SDKSMTRequestFailed when the vmcp command
           fails, or when it exits with rc=0 but CP reports
           "A PCI function was not found.", i.e. the host has no PCI
           function.
        """
        rh = self._rh
        log_tag = "VMCPHandler.query_pcif"

        args = ["query", "pcif"]
        result = self._run(args)

        if result["overallRC"] != 0:
            # _run() already recorded the failure in rh.results.
            results = rh.results
            results.pop('logEntries', None)
            msg = ("Failed to query PCIF list via vmcp. Results: %s"
                   % str(results))
            rh.printSysLog("%s: %s" % (log_tag, msg))
            raise exception.SDKSMTRequestFailed(results, msg)

        # vmcp exits rc=0 but prints "A PCI function was not found." when the
        # host has no PCI function hardware at all.
        if "A PCI function was not found." in result["response"]:
            msg = msgs.msg['0405'][1] % (
                modId, "PCIF list", "vmcp query pcif", result["response"])
            rh.printLn("ES", msg)
            rh.updateResults(msgs.msg['0405'][0])
            rh.printSysLog("%s: no PCIF hardware on host, recorded as failure"
                           % log_tag)
            raise exception.SDKSMTRequestFailed(rh.results, msg)

        pcif_list = []
        for line in result["response"].splitlines():
            # Parse by token semantics rather than fixed positions so the
            # parser stays correct across z/VM releases and PCI states.
            #
            # Known formats (tokens shown individually):
            #   ATTACHED: PCIF <dev> ATTACHED TO <userid> <dev> ENABLED|DISABLED <type>
            #   FREE:     PCIF <dev> FREE ENABLED|DISABLED <type>
            #
            # Strategy:
            #   - Require "PCIF" token; the token that follows is the device number.
            #   - "ATTACHED" or "FREE" token determines status.
            #   - When ATTACHED, the token after "TO" is the owning userid.
            #   - "ENABLED" or "DISABLED" token is the state; everything after
            #     it on the line is the type.
            pcif_info = line.upper().split()
            if "PCIF" not in pcif_info:
                continue
            pcif_idx = pcif_info.index("PCIF")
            if pcif_idx + 1 >= len(pcif_info):
                rh.printSysLog(
                    "%s: skipping malformed line (no token after PCIF): %r"
                    % (log_tag, line))
                continue
            pcif_id = pcif_info[pcif_idx + 1]

            if "ATTACHED" in pcif_info:
                status = "ATTACHED"
                to_idx = pcif_info.index("TO") if "TO" in pcif_info else -1
                userid = pcif_info[to_idx + 1] if to_idx >= 0 and to_idx + 1 < len(pcif_info) else ""
            elif "FREE" in pcif_info:
                status = "FREE"
                userid = ""
            else:
                rh.printSysLog(
                    "%s: skipping line with unknown status: %r"
                    % (log_tag, line))
                continue

            if "ENABLED" in pcif_info:
                state = "ENABLED"
                state_idx = pcif_info.index("ENABLED")
            elif "DISABLED" in pcif_info:
                state = "DISABLED"
                state_idx = pcif_info.index("DISABLED")
            else:
                rh.printSysLog(
                    "%s: skipping line with no ENABLED/DISABLED token: %r"
                    % (log_tag, line))
                continue

            # Everything after the state token is the type string.
            pcif_type = " ".join(pcif_info[state_idx + 1:])
            if not pcif_type:
                rh.printSysLog(
                    "%s: skipping line with no type after state: %r"
                    % (log_tag, line))
                continue
            pcif_list.append({
                "pcif": pcif_id,
                "status": status,
                "userid": userid,
                "state": state,
                "type": pcif_type,
            })

        rh.printSysLog(
            "Exit %s, entries found: %d" % (log_tag, len(pcif_list)))
        return pcif_list

    def query_storage(self):
        """
        Query total and standby storage of the z/VM LPAR.

        Output:
           dict with keys:
             'lparMemTotal'   - e.g. "65536M";  "no info" on error
             'lparMemStandby' - e.g. "0";        "no info" on error
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.query_storage")

        lparMemTotal = "no info"
        lparMemStandby = "no info"

        result = self._run(["query", "storage"])
        output = result["response"]
        if result["overallRC"] == 0:
            # Normalise:  "STORAGE = 65536M  STANDBY = 0  REMAINDER = 0"
            #         →   ["STORAGE", "65536M", "STANDBY", "0", ...]
            parts = output.upper().replace('=', ' ').split()
            try:
                if 'STORAGE' in parts:
                    lparMemTotal = parts[parts.index('STORAGE') + 1]
                if 'STANDBY' in parts:
                    lparMemStandby = parts[parts.index('STANDBY') + 1]
            except (ValueError, IndexError):
                rh.printSysLog(
                    "VMCPHandler.query_storage: unexpected output: " + output)

        rh.printSysLog(
            "Exit VMCPHandler.query_storage, total: %s standby: %s"
            % (lparMemTotal, lparMemStandby))
        return {"lparMemTotal": lparMemTotal, "lparMemStandby": lparMemStandby}

    def query_cplevel(self):
        """
        Query the z/VM CP level and IPL date/time.
        Output:
           ipl - the IPL line as a string,
                 e.g. "IPL at 01/15/24 08:30:00 EST"; "" on error / not found
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.query_cplevel")

        ipl = ""
        result = self._run(["query", "cplevel"])
        output = result["response"]
        if result["overallRC"] == 0:
            for line in output.splitlines():
                if "IPL" in line:
                    ipl = line.strip()
                    break

        rh.printSysLog("Exit VMCPHandler.query_cplevel, ipl: " + ipl)
        return ipl

    def deactivate(self, userid, force=False):
        """
        Deactivate (log off) a virtual machine via vmcp.
        Input:
           userid - target virtual machine userid (str)
           force  - True → append IMMED to the vmcp force logoff command
                    (default False)

        Output:
           dict with keys:
             response   - decoded stdout string; empty string on failure
             overallRC  - 0 on success, non-zero on failure
        """
        rh = self._rh

        rh.printSysLog(
            "Enter VMCPHandler.deactivate, userid: %s force: %s"
            % (userid, str(force)))

        # Step 1: Check whether the guest is logged on.
        results = vmUtils.isLoggedOn(rh, userid)
        if results['overallRC'] != 0:
            # Cannot determine the log on/off state.
            # Message already included.  Act as if it is 'on'.
            pass
        elif results['rs'] == 0:
            # State is powered on.
            pass
        else:
            # Reset values for rest of subfunction
            results['overallRC'] = 0
            results['rc'] = 0
            results['rs'] = 0
            rh.updateResults(results)
            return {"response": "", "overallRC": 0}

        rh.printSysLog(
            "VMCPHandler.deactivate: %s is logged on" % userid)

        # Step 2: Force logoff — with IMMED if -f IMMED was requested.
        # The guest may log off between the status check and the FORCE
        # (HCP045E); that is the desired end state, so it is tolerated, as
        # the SMAPI path tolerates rc 200 / rs 12 or 16.
        args = ["force", userid, "logoff"]
        if force:
            args.append("IMMED")

        response = self._run(args, tolerated=NOT_LOGGED_ON_PATTERN)
        rh.printSysLog("Exit VMCPHandler.deactivate, rc: " +
                       str(response['overallRC']))
        return response

    def get_cpu_count(self):
        """
        To get LPAR total cpu and cpu in use

        Returns cpu_total and cpu_use.
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.get_cpu_count")

        cpu_total = 0
        cpu_use = 0

        result = self._run(['QUERY', 'PROCESSORS', 'EXPANDED'])
        if result['overallRC'] != 0:
            rh.printSysLog(
                "Exit VMCPHandler.get_cpu_count, vmcp failed, returning (0,0)")
            return cpu_total, cpu_use

        for line in result['response'].splitlines():
            parts = line.split()
            if len(parts) < 4 or parts[0] != 'PROCESSOR':
                continue
            status_row = parts[2]
            type_row = parts[3]
            if (status_row.find('MASTER') != -1 or
                    status_row == 'ALTERNATE' or
                    status_row == 'PARKED'):
                cpu_use += 1
            if type_row in ('CP', 'IFL'):
                cpu_total += 1

        rh.printSysLog("Exit VMCPHandler.get_cpu_count, "
                       "total: %d use: %d" % (cpu_total, cpu_use))

        return cpu_total, cpu_use

    def purge_reader(self):
        """
        Purge all reader files for rh.userid

        Returns a standard results dict.
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.purge_reader, userid: " + rh.userid)
        result = self._run(['PURGE', rh.userid, 'RDR', 'ALL'])
        rh.printSysLog("Exit VMCPHandler.purge_reader, rc: " +
                       str(result['overallRC']))
        return result

    def create_nic_for_guest(self, userid, vdev):
        """
        Create a QDIO NIC at virtual device address <vdev> for rh.userid.

        Returns a standard results dict.
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.create_nic_for_guest, "
                       "userid: %s vdev: %s" % (userid, vdev))

        result = self._run_for(userid, "DEFINE NIC %s TYPE QDIO" % vdev)

        if result['overallRC'] != 0:
            rh.printLn("ES",
                       "VMCPHandler.create_nic_for_guest failed for "
                       "userid: %s vdev: %s rc: %s response: %s"
                       % (userid, vdev, result['overallRC'],
                          result['response']))
            rh.updateResults(result)
            rh.printSysLog("Exit VMCPHandler.create_nic_for_guest, rc: " +
                           str(result['overallRC']))
            return result

        verify = self._run(['QUERY', 'NIC', 'USERID', userid, vdev])
        if verify['overallRC'] == 0:
            rh.printSysLog("VMCPHandler.create_nic_for_guest verify: "
                           "NIC %s for %s confirmed created (QUERY NIC rc=0)"
                           % (vdev, userid))
        else:
            rh.printLn("ES",
                       "VMCPHandler.create_nic_for_guest verify: "
                       "NIC %s absent for %s after DEFINE "
                       "(QUERY NIC rc=%s response: %s)"
                       % (vdev, userid, verify['overallRC'],
                          verify['response']))
            result = {'overallRC': 2, 'rc': 2, 'rs': 0, 'errno': 0,
                      'strError': verify['response'],
                      'response': verify['response'],
                      'nic_not_created': True}
            rh.updateResults(result)

        rh.printSysLog("Exit VMCPHandler.create_nic_for_guest, rc: " +
                       str(result['overallRC']))
        return result

    def query_osa(self):
        """Query OSA devices and their status."""
        DEVTYPE_MAP = {'OSH': 'OSA'}
        OSA_info = {}

        result = self._run(['QUERY', 'OSA'])
        if result['overallRC'] != 0:
            return OSA_info

        for line in result.get('response', '').splitlines():
            parts = line.split()
            if len(parts) < 3 or parts[0] != 'OSA':
                continue
            osa_addr = parts[1]
            if parts[2] != 'ATTACHED':
                continue
            devtype = 'OSA'
            if 'DEVTYPE' in parts:
                dt_idx = parts.index('DEVTYPE')
                if dt_idx + 1 < len(parts):
                    devtype = parts[dt_idx + 1]
            osa_type = DEVTYPE_MAP.get(devtype, devtype)
            OSA_info.setdefault(osa_type, {'FREE': [], 'BOXED': [],
                                           'OFFLINE': [], 'ATTACHED': []})
            attached_id = parts[4] if len(parts) > 4 else 'UNKNOWN'
            OSA_info[osa_type]['ATTACHED'].append((attached_id, osa_addr))

        free_result = self._run(['QUERY', 'OSA', 'FREE'])
        if free_result['overallRC'] == 0:
            for token in free_result.get('response', '').split(','):
                token_parts = token.split()
                if (len(token_parts) >= 3 and token_parts[0] == 'OSA' and
                        'FREE' in token_parts):
                    OSA_info.setdefault(
                        'OSA', {'FREE': [], 'BOXED': [],
                                'OFFLINE': [], 'ATTACHED': []})
                    OSA_info['OSA']['FREE'].append(token_parts[1])

        return OSA_info

    def query_fcp_formatted(self):
        """
        Query FCP devices and return formatted output compatible with
        smcli System_WWPN_Query (6 lines per device).

        Replaces: smcli System_WWPN_Query -k OWNER=YES
        CP command: QUERY FCP WWPN
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.query_fcp_formatted, userid: " +
                       rh.userid)

        raw = self._run(['QUERY', 'FCP', 'WWPN'])

        if raw['overallRC'] != 0:
            raw['rc'] = 4
            raw['rs'] = 28
            raw['errno'] = 0
            raw['strError'] = ''
            rh.printSysLog(
                "Exit VMCPHandler.query_fcp_formatted, rc: " +
                str(raw['overallRC']))
            return raw

        raw_lines = [line for line in raw['response'].splitlines() if line.strip()]

        out_lines = []
        i = 0
        while i + 2 < len(raw_lines):
            line1 = raw_lines[i]
            line2 = raw_lines[i + 1]
            line3 = raw_lines[i + 2]
            parts1 = line1.split()

            # line1 must start with 'FCP' to mark the start of a new block
            if not parts1 or parts1[0].upper() != 'FCP':
                i += 1
                continue

            # line1: FCP  <addr>  NPIV WWPN <npiv_wwpn>
            addr = parts1[1]
            npiv_wwpn = 'NONE'
            if 'WWPN' in parts1:
                wi = parts1.index('WWPN')
                npiv_wwpn = parts1[wi + 1] if wi + 1 < len(parts1) else 'NONE'

            # line2: CHPID <nn>  PERM WWPN <phys_wwpn>
            parts2 = line2.split()
            chpid = 'NONE'
            phys_wwpn = 'NONE'
            if 'CHPID' in parts2:
                ci = parts2.index('CHPID')
                chpid = parts2[ci + 1] if ci + 1 < len(parts2) else 'NONE'
            if 'WWPN' in parts2:
                wi = parts2.index('WWPN')
                phys_wwpn = parts2[wi + 1] if wi + 1 < len(parts2) else 'NONE'

            # line3: ATTACHED TO <userid>  -or-  FREE  -or-  OFFLINE (or other)
            parts3 = line3.split()
            if parts3 and parts3[0].upper() == 'ATTACHED':
                # "ATTACHED TO <userid>"
                status = 'Active'
                owner = parts3[2] if len(parts3) > 2 else 'NONE'
            elif parts3 and parts3[0].upper() == 'FREE':
                status = 'Free'
                owner = 'NONE'
            else:
                # OFFLINE, or a state not known here: never report the
                # device as free, so that it is not offered for allocation.
                status = 'Offline'
                owner = 'NONE'

            out_lines.append('FCP device number: %s' % addr)
            out_lines.append('  Status: %s' % status)
            out_lines.append('  NPIV world wide port number: %s' % npiv_wwpn)
            out_lines.append('  Channel path ID: %s' % chpid)
            out_lines.append('  Physical world wide port number: %s' % phys_wwpn)
            out_lines.append('  Owner: %s' % owner)

            i += 3

        result = {
            'overallRC': 0,
            'rc': 0,
            'rs': 0,
            'errno': 0,
            'strError': '',
            'response': '\n'.join(out_lines),
        }
        rh.printSysLog("Exit VMCPHandler.query_fcp_formatted, rc: 0, "
                       "devices: %d" % (len(out_lines) // 6))
        return result

    def add_disk(self, vdev, mode):
        """
        Add a disk to the active configuration.

        Replaces: smcli Image_Disk_Create
        CP command: FOR <userid> CMD LINK * <vdev> <vdev> <mode>
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.add_disk, userid: %s vdev: %s "
                       "mode: %s" % (rh.userid, vdev, mode))

        # FOR <userid> CMD LINK * <vdev> <vdev> <mode>
        result = self._run_for(rh.userid, "LINK * %s %s %s" % (vdev, vdev, mode))
        if result['overallRC'] != 0:
            rh.printLn("ES",
                       "VMCPHandler.add_disk failed for "
                       "userid: %s vdev: %s mode: %s rc: %s response: %s"
                       % (rh.userid, vdev, mode, result['overallRC'],
                          result['response']))
            rh.updateResults(result)
            rh.printSysLog("Exit VMCPHandler.add_disk, rc: " +
                           str(result['overallRC']))
            return result

        # Post-action verification (Privilege Class B)
        verify = self._run(['QUERY', 'MDISK', 'USERID', rh.userid, vdev, 'DETAILS'])
        if verify['overallRC'] == 0:
            rh.printSysLog("VMCPHandler.add_disk verify: "
                           "MDISK %s for %s is linked"
                           % (vdev, rh.userid))
            result['response'] = verify['response']
        else:
            rh.printLn("ES",
                       "VMCPHandler.add_disk verify: "
                       "MDISK %s not linked for %s after LINK "
                       "(QUERY MDISK rc=%s response: %s)"
                       % (vdev, rh.userid, verify['overallRC'], verify.get('response', '')))
            result = {
                'overallRC': 2,
                'rc': 2,
                'rs': 0,
                'errno': 0,
                'strError': verify.get('response', ''),
                'response': verify.get('response', ''),
                'disk_not_linked': True,
            }
            rh.updateResults(result)

        rh.printSysLog("Exit VMCPHandler.add_disk, rc: " +
                       str(result['overallRC']))
        return result

    def activate(self, userid):
        """
        Activate (log on) a virtual machine via vmcp.
        Input:
           userid - target virtual machine userid (str)

        Output:
           dict with keys:
             response   - vmcp output
             overallRC  - 0 on success or already logged on,
                          non-zero on failure
        """
        rh = self._rh

        rh.printSysLog("Enter VMCPHandler.activate, userid: " + userid)

        # Step 1: Check whether the guest is already logged on.
        results = vmUtils.isLoggedOn(rh, userid)
        if results['overallRC'] != 0:
            # Cannot determine the log on/off state.
            # Message already included.  Act as if it is 'off'.
            pass
        elif results['rs'] == 1:
            # State is logged off.
            pass
        else:
            # Already logged on.  Reset values for rest of subfunction
            results['overallRC'] = 0
            results['rc'] = 0
            results['rs'] = 0
            rh.updateResults(results)
            rh.printSysLog(
                "Exit VMCPHandler.activate, %s is already logged on" % userid)
            return {"response": "", "overallRC": 0}

        rh.printSysLog(
            "VMCPHandler.activate: %s is logged off" % userid)

        # Step 2: XAUTOLOG the guest.
        # The guest may log on between the status check and the XAUTOLOG
        # (HCP054E); that is the desired end state, so it is tolerated, as
        # the SMAPI path tolerates rc 200 / rs 8.
        args = ["xautolog", userid]

        result = self._run(args, tolerated=ALREADY_LOGGED_ON_PATTERN)
        rc = result["overallRC"]
        if rc != 0 and rh.results['overallRC'] == 0:
            # Make sure a failed logon is always visible to callers that
            # inspect rh.results, even if _run did not record it.
            rh.updateResults(msgs.msg['0405'][0])
        rh.printSysLog("Exit VMCPHandler.activate, rc: " + str(rc))
        return result

    def query_image_performance(self):
        """
        Collect MEMORY_IN_USE using VMCP QUERY FRAMES.
        Only MEMORY_IN_USE is consumed by the caller (getHost.getGeneralInfo).

        Input:
            None - uses the request handle associated with the VMCPHandler.

        Output:
            overallRC - return code (0 for success, 1 for failure)
            response  - string containing "MEMORY_IN_USE=<pages>" on success,
                        or an error message on failure
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.query_image_performance, userid: " + rh.userid)

        frames_output = self._run(["query", "frames"])
        rc = frames_output["overallRC"]
        if rc != 0:
            rh.printSysLog("Exit VMCPHandler.query_image_performance, rc: " + str(rc))
            return {"overallRC": rc, "response": frames_output["response"]}

        frames_out = frames_output["response"]

        # QUERY FRAMES prints an "All Frames" section followed by per-range
        # sections ("Frames < 2G", "Frames > 2G") that are subsets of it.
        # Take each value from "All Frames" when it is there; only fall back
        # to summing the per-range sections when it is not, so no value is
        # counted twice.
        parts = re.split(r"^([^\n:]+):[ \t]*$", frames_out, flags=re.MULTILINE)
        sections = {"all frames": parts[0]}
        for name, body in zip(parts[1::2], parts[2::2]):
            sections[name.strip().lower()] = body

        def frames_value(field):
            pattern = field + r"=(\d+)"
            found = re.findall(pattern, sections.get("all frames", ""))
            if not found:
                found = [x for name, body in sections.items()
                         if name != "all frames"
                         for x in re.findall(pattern, body)]
            return sum(int(x) for x in found)

        configured = frames_value("Configured")

        free_frames = sum(
            frames_value(field) for field in (
                "GlobalClearedAvail",
                "GlobalUnclearedAvail",
                "LocalClearedAvail",
                "LocalUnclearedAvail",
            )
        )

        memory_in_use = configured - free_frames
        rh.printSysLog("Exit VMCPHandler.query_image_performance, rc: " + str(rc))

        return {"overallRC": rc, "response": "MEMORY_IN_USE=%d" % memory_in_use}

    def _run_optional(self, vmcp_args):
        """Run one vmcp command without failing the surrounding request.

        _run records a hard error when the command fails.  Paging and
        spool allocation are optional host-info fields, so a missing
        class D privilege or a missing vmcp is taken back out of the
        request results and reported as a warning.  The command goes
        through _run with a short timeout so a hung vmcp cannot hold
        the host-info cache lock.
        """
        rh = self._rh
        saved = {}
        for key in ('overallRC', 'rc', 'rs', 'errno', 'strError', 'response'):
            if key in rh.results:
                saved[key] = rh.results[key]
        result = self._run(vmcp_args, output=True,
                           timeout=_ALLOC_VMCP_TIMEOUT_SECONDS)
        if result["overallRC"] != 0:
            for key, value in saved.items():
                rh.results[key] = value
            detail = result.get("output") or result["response"]
            detail = " ".join(detail.split())
            if len(detail) > 200:
                detail = detail[:200]
            rh.printLn("WS", "VMCP %s failed: %s" % (
                " ".join(vmcp_args), detail or "no output"))
        return result

    def query_alloc_page(self):
        """QUERY ALLOC PAGE.  None when the data cannot be collected."""
        return self._query_alloc("PAGE")

    def query_alloc_spool(self):
        """QUERY ALLOC SPOOL.  None when the data cannot be collected."""
        return self._query_alloc("SPOOL")

    def _query_alloc(self, alloc_type):
        """Collect one QUERY ALLOC report.

        One vmcp invocation.  Returns the dict from parse_alloc_response,
        or None when vmcp is unavailable, the guest lacks privilege
        class D, or the output cannot be parsed.

        Paging and spool allocation are optional host-info fields, so an
        unexpected exception (a bug) does not fail the host-info request:
        it is logged with its traceback in the zvmsdk log, a warning is
        added to the response, and None is returned.
        """
        rh = self._rh
        label = alloc_type.lower()
        rh.printSysLog("Enter VMCPHandler.query_alloc_%s" % label)
        try:
            result = self._run_optional(
                [_ALLOC_BUFFER, "QUERY", "ALLOC", alloc_type])
            if result["overallRC"] != 0:
                rh.printSysLog(
                    "Exit VMCPHandler.query_alloc_%s, no data" % label)
                return None
            parsed = parse_alloc_response(result["response"])
            if parsed is None:
                first = " ".join(result["response"].split())[:200]
                suffix = (": " + first) if first else ""
                rh.printLn(
                    "WS",
                    "QUERY ALLOC %s returned no usable allocation data%s" %
                    (alloc_type, suffix))
            rh.printSysLog("Exit VMCPHandler.query_alloc_%s" % label)
            return parsed
        except Exception as exc:
            log.LOG.exception("Unexpected error in QUERY ALLOC %s",
                              alloc_type)
            rh.printLn("WS", "QUERY ALLOC %s failed with an unexpected "
                       "error: %s" % (alloc_type, exc))
            return None

    def ssi_info(self):
        """
        Query and collect z/VM SSI cluster information using VMCP.

        Input:
           None - uses the request handle associated with the VMCPHandler.

        Output:
           Dictionary containing:
              response - list of formatted SSI information
              rc  - return code from the VMCP QUERY SSI command
        """

        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.ssi_info")

        args = ['QUERY', 'SSI']

        results = self._run(args)

        vmcp_response = results["response"]
        rc = results["overallRC"]

        # Host is not a member of an SSI cluster
        if "This system is not a member of an SSI cluster." in vmcp_response:
            rh.printSysLog(
                "Exit VMCPHandler.ssi_info - Host is not a member of an SSI cluster."
            )
            return {"response": [], "rc": rc}

        response = []

        # Parse SSI information
        ssi_name = re.search(r"SSI Name:\s*(.+)", vmcp_response)
        ssi_mode = re.search(r"SSI Mode:\s*(.+)", vmcp_response)
        cst = re.search(r"Cross-System Timeouts:\s*(.+)", vmcp_response)
        pdr = re.search(
            r"SSI Persistent Data Record \(PDR\) device:\s*(\S+)\s+on\s+(\S+)",
            vmcp_response
        )

        if ssi_name:
            response.append("ssi_name = %s" % ssi_name.group(1))
        if ssi_mode:
            response.append("ssi_mode = %s" % ssi_mode.group(1))
        if pdr:
            response.append("ssi_pdr = %s_on_%s" % (pdr.group(1), pdr.group(2)))
        if cst:
            response.append("cross_system_timeouts = %s" % cst.group(1))

        # Parse member information
        member_pattern = re.compile(
            r"^\s*(\d+)\s+(\S+)\s+(\S+)"
            r"(?:\s+(\d{2}/\d{2}/\d{2})\s+(\d{2}:\d{2}:\d{2})"
            r"\s+(\d{2}/\d{2}/\d{2})\s+(\d{2}:\d{2}:\d{2}))?$",
            re.MULTILINE
        )

        member_matches = list(member_pattern.finditer(vmcp_response))

        response.append("output.ssiInfoCount = %d" % len(member_matches))
        response.append("")

        for match in member_matches:
            (
                slot,
                system_id,
                state,
                pdr_date,
                pdr_time,
                recv_date,
                recv_time,
            ) = match.groups()

            if system_id == "--------":
                system_id = "N/A"

            pdr_hb = (
                "%s_%s" % (pdr_date, pdr_time)
                if pdr_date and pdr_time else "N/A"
            )

            recv_hb = (
                "%s_%s" % (recv_date, recv_time)
                if recv_date and recv_time else "N/A"
            )

            response.extend([
                "member_slot = %s" % slot,
                "member_system_id = %s" % system_id,
                "member_state = %s" % state,
                "member_pdr_heartbeat = %s" % pdr_hb,
                "member_received_heartbeat = %s" % recv_hb,
                ""
            ])

        rh.printSysLog("Exit VMCPHandler.ssi_info, rc: " + str(rc))

        return {"response": response, "rc": rc}

    def attach_device(self):
        """
        Attach a virtual device to a z/VM guest using the VMCP ATTACH command.

        Input:
           None - uses the request handle associated with the VMCPHandler,
                which contains:
                parms['vaddr'] - virtual device address
                parms['raddr'] - real device address
                parms['mode']  - device access mode
                               (0 = read-write, 1 = read-only)
                userid          - target guest userid

        Output:
         overallRC - return code (0 for success, 1 for failure)
         response  - VMCP command output
        """

        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.attach_device, userid: " + rh.userid)

        args = ["ATTACH", rh.parms['raddr'], "TO", rh.userid,
                "AS", rh.parms['vaddr']]
        # Add read-only option if requested.
        # rh.parms['mode'] is 0 (read-write) or 1 (read-only).
        # z/VM CP ATTACH uses the keyword READONLY — not "RO" or "1".
        if str(rh.parms.get('mode', 0)) == '1':
            args.append("READONLY")

        response = self._run(args)
        rc = response["overallRC"]

        rh.printSysLog("Exit VMCPHandler.attach_device, rc: " + str(rc))
        return response

    def detach_device(self):
        """
        Detach a virtual device from a z/VM guest using the VMCP DETACH command.

        Input:
           None - uses the request handle associated with the VMCPHandler,
                which contains:
                parms['vaddr'] - virtual device address to be detached
                userid          - guest userid used for logging

            Output:
             overallRC - 0 on success or if the device is not attached
                         (HCP040E is tolerated), non-zero on any other failure
             response  - VMCP command output
        """

        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.detach_device, userid: " + rh.userid)
        args = ["FOR", rh.userid, "CMD", "DETACH", rh.parms['vaddr']]

        response = self._run(args, tolerated=NOT_ATTACHED_PATTERN)
        rc = response["overallRC"]

        rh.printSysLog("Exit VMCPHandler.detach_device, rc: " + str(rc))
        return response

    def relocate_vm(self):
        """
        Execute VMRELOCATE MOVE using VMCP.
        Uses the request handle associated with the VMCPHandler.
        """

        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.relocate_vm")

        args = ["VMRELOCATE", "MOVE", rh.userid]

        # Destination
        if 'dest' in rh.parms:
            args.extend([
                "TO",
                rh.parms['dest']
            ])

        # Force options
        forceOption = ''

        if 'forcearch' in rh.parms:
            forceOption = "ARCHITECTURE "

        if 'forcedomain' in rh.parms:
            forceOption = forceOption + "DOMAIN "

        if 'forcestorage' in rh.parms:
            forceOption = forceOption + "STORAGE "

        if forceOption != '':
            args.extend([
                "FORCE"
            ])
            args.extend(forceOption.split())

        # Immediate
        if 'immediate' in rh.parms:
            args.append("IMMEDIATE")

        # Max Total
        if 'maxTotal' in rh.parms:
            if rh.parms['maxTotal'] == -1:
                args.extend([
                    "MAXTotal",
                    "NOLIMIT"
                ])
            else:
                args.extend([
                    "MAXTotal",
                    str(rh.parms['maxTotal']),
                    "SEC"
                ])

        # Max Quiesce
        if 'maxQuiesce' in rh.parms:
            if rh.parms['maxQuiesce'] == -1:
                args.extend([
                    "MAXQuiesce",
                    "NOLIMIT"
                ])
            else:
                args.extend([
                    "MAXQuiesce",
                    str(rh.parms['maxQuiesce']),
                    "SEC"
                ])

        rh.printSysLog(
            "VMCP VMRELOCATE params: " + str(args)
        )

        response = self._run(args, output=True)

        rh.printSysLog(
            "Exit VMCPHandler.relocate_vm, rc: " +
            str(response["overallRC"])
        )

        return response

    def query_vswitch_details(self):
        """
        Query per-NIC byte statistics for one or all VSwitches using VMCP.
        Runs: sudo /sbin/vmcp --buffer=1M QUERY VSWITCH DETAILS

        Output:
           dict containing:
             response - parsed dictionary with keys:
                          'vswitch_count': int
                          'vswitches': list of dicts with 'vswitch_name' and
                                       'nics' (per-NIC statistics dicts)
             rc       - 0 on success, non-zero on failure
        """

        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.query_vswitch_details")

        # vmcp's default 8 KB buffer truncates any response larger than
        # the buffer: vmcp prints the first part, writes a truncation
        # message to stderr, and exits with rc 2.  Request 1 MB for the
        # per-NIC details.  vmcp accepts buffer sizes from 4K to 1M.
        results = self._run(
            ["--buffer=1M", "QUERY", "VSWITCH", "DETAILS"])
        rc = results["overallRC"]

        if rc != 0 or not results["response"]:
            rh.printSysLog(
                "Exit VMCPHandler.query_vswitch_details, rc: " + str(rc))
            return {
                "response": {"vswitch_count": 0, "vswitches": []},
                "rc": rc
            }

        raw_lines = results["response"].splitlines()

        vswitches = []
        current_vsw = None
        current_nic = None
        in_nic_section = False

        for line in raw_lines:
            stripped = line.strip()

            # VSWITCH SYSTEM VSICIC Type: QDIO Connected: 38 ...
            vsw_match = re.match(
                r'^VSWITCH\s+\S+\s+(\S+)',
                stripped,
                re.IGNORECASE)

            if vsw_match:
                # Save previous NIC
                if current_nic is not None and current_vsw is not None:
                    current_vsw['nics'].append(current_nic)
                    current_nic = None

                # Save previous VSwitch
                if current_vsw is not None:
                    vswitches.append(current_vsw)

                current_vsw = {
                    'vswitch_name': vsw_match.group(1),
                    'nics': []
                }

                in_nic_section = False
                continue

            if current_vsw is None:
                continue

            # NIC information starts after this section.
            if re.match(
                    r'^Adapter Connections:',
                    stripped,
                    re.IGNORECASE):
                in_nic_section = True
                continue

            # Adapter Owner: IAAS0151 NIC: 1000.P00 Name: HYD1G1
            if in_nic_section:
                adp_match = re.match(
                    r'^Adapter Owner:\s+(\S+)\s+NIC:\s+([0-9A-Fa-f]+)',
                    stripped,
                    re.IGNORECASE)

                if adp_match:
                    # Save previous NIC
                    if current_nic is not None:
                        current_vsw['nics'].append(current_nic)

                    current_nic = {
                        'userid': adp_match.group(1),
                        'vdev': adp_match.group(2),
                        'nic_fr_rx': '0',
                        'nic_fr_rx_dsc': '0',
                        'nic_fr_rx_err': '0',
                        'nic_fr_tx': '0',
                        'nic_fr_tx_dsc': '0',
                        'nic_fr_tx_err': '0',
                        'nic_rx': '0',
                        'nic_tx': '0'
                    }
                    continue

            # RX Packets
            rx_pkt = re.match(
                r'^RX Packets:\s+(\d+)\s+Discarded:\s+(\d+)\s+Errors:\s+(\d+)',
                stripped,
                re.IGNORECASE)

            if rx_pkt and current_nic is not None:
                current_nic['nic_fr_rx'] = rx_pkt.group(1)
                current_nic['nic_fr_rx_dsc'] = rx_pkt.group(2)
                current_nic['nic_fr_rx_err'] = rx_pkt.group(3)
                continue

            # TX Packets
            tx_pkt = re.match(
                r'^TX Packets:\s+(\d+)\s+Discarded:\s+(\d+)\s+Errors:\s+(\d+)',
                stripped,
                re.IGNORECASE)

            if tx_pkt and current_nic is not None:
                current_nic['nic_fr_tx'] = tx_pkt.group(1)
                current_nic['nic_fr_tx_dsc'] = tx_pkt.group(2)
                current_nic['nic_fr_tx_err'] = tx_pkt.group(3)
                continue

            # RX/TX Bytes
            bytes_match = re.match(
                r'^RX Bytes:\s+(\d+)\s+TX Bytes:\s+(\d+)',
                stripped,
                re.IGNORECASE)

            if bytes_match and current_nic is not None:
                current_nic['nic_rx'] = bytes_match.group(1)
                current_nic['nic_tx'] = bytes_match.group(2)
                continue

        if current_nic is not None and current_vsw is not None:
            current_vsw['nics'].append(current_nic)

        if current_vsw is not None:
            vswitches.append(current_vsw)

        response = {
            'vswitch_count': len(vswitches),
            'vswitches': vswitches
        }

        rh.printSysLog(
            "Exit VMCPHandler.query_vswitch_details, rc: " + str(rc))

        return {"response": response, "rc": rc}

    def is_nic_coupled(self, userid, vdev):
        """
        Check whether a virtual NIC is coupled to a VSWITCH for a target guest.
        Only VSWITCH couplings are checked: Feilong never couples a NIC to a
        guest LAN.

        Equivalent command:
            vmcp "QUERY VSWITCH ALL DETAILS USERID <userid>"

        Input:
           userid - target virtual machine userid (str)
           vdev   - virtual device address, e.g. "1000" or "0600" (str)

        Output:
           dict with keys:
             coupled   - True if NIC is connected to a VSWITCH, False otherwise
             response  - decoded stdout string
             overallRC - 0 on success, non-zero on failure
             rc        - 0 on success, non-zero on failure
             rs        - 0
             errno     - 0
             strError  - error string if any
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.is_nic_coupled, userid: %s vdev: %s"
                       % (userid, vdev))
        vdev_norm = '%04X' % int(vdev, 16)
        result = self._run(
            ["QUERY", "VSWITCH", "ALL", "DETAILS", "USERID", userid],
            tolerated=NO_VSWITCH_ADAPTER_PATTERN,
            output=True)
        if result['overallRC'] != 0:
            err_msg = result.get('output', '') or result.get('response', '')
            strError = ("QUERY VSWITCH failed for %s, rc: %s"
                        % (userid, result['overallRC']))
            if err_msg:
                strError += ": %s" % err_msg.strip()
            return {
                'coupled': False,
                'response': result.get('response', ''),
                'overallRC': result['overallRC'],
                'rc': result['overallRC'],
                'rs': 0,
                'errno': 0,
                'strError': strError
            }
        response = result.get('response', '')
        # In 'QUERY VSWITCH ALL DETAILS USERID <userid>', coupled NICs appear as:
        # "Adapter Owner: <userid> NIC: <vdev>.P00 Name: ... Type: QDIO"
        pattern = r'Adapter\s+Owner:\s+%s\s+NIC:\s+%s(?:\.P\d\d|\s|$)' % (
            re.escape(userid.upper()),
            re.escape(vdev_norm))
        coupled = bool(re.search(pattern, response, re.IGNORECASE))
        rh.printSysLog("Exit VMCPHandler.is_nic_coupled, coupled: %s"
                       % coupled)
        return {
            'coupled': coupled,
            'response': response,
            'overallRC': 0,
            'rc': 0,
            'rs': 0,
            'errno': 0,
            'strError': ''
        }

    def delete_nic_for_guest(self, userid, vdev):
        """
        Detach a NIC from the active configuration of a target guest.
        First verifies whether the NIC exists using
        'QUERY NIC USERID <userid> <vdev>'.

        Equivalent command:
            vmcp "FOR <userid> CMD DETACH NIC <vdev>"

        Input:
           userid - target virtual machine userid (str)
           vdev   - virtual device address, e.g. "1000" or "0600" (str)

        Output:
           dict with keys:
             overallRC     - 0 on success, non-zero on failure
             rc            - 0 on success, non-zero on failure
             rs            - 0
             errno         - 0
             nic_not_found - True if NIC was absent before DETACH (overallRC=0)
             response      - command output string
             strError      - error output string
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.delete_nic_for_guest, "
                       "userid: %s vdev: %s" % (userid, vdev))

        vdev_norm = '%04X' % int(vdev, 16)
        # Check if NIC exists on the guest
        verify = self._run(
            ['QUERY', 'NIC', 'USERID', userid, vdev_norm],
            tolerated=NIC_NOT_FOUND_PATTERN,
            output=True)
        if verify['overallRC'] != 0:
            # Query failed for an unexpected reason (e.g. privilege error)
            err_msg = verify.get('output', '') or verify.get('response', '')
            strError = ("QUERY NIC failed for %s %s, rc: %s"
                        % (userid, vdev_norm, verify['overallRC']))
            if err_msg:
                strError += ": %s" % err_msg.strip()
            return {
                'overallRC': verify['overallRC'],
                'rc': verify['overallRC'],
                'rs': 0,
                'errno': 0,
                'strError': strError,
                'response': verify.get('response', '')
            }

        if re.search(NIC_NOT_FOUND_PATTERN, verify['response']):
            rh.printSysLog(
                "VMCPHandler.delete_nic_for_guest verify: "
                "NIC %s absent for %s before DETACH"
                % (vdev_norm, userid))
            return {
                'overallRC': 0,
                'rc': 0,
                'rs': 0,
                'errno': 0,
                'strError': verify['response'],
                'response': verify['response'],
                'nic_not_found': True
            }

        result = self._run_for(userid, "DETACH NIC %s" % vdev_norm)
        if result['overallRC'] != 0:
            rh.printLn("ES",
                       "VMCPHandler.delete_nic_for_guest failed for "
                       "userid: %s vdev: %s rc: %s response: %s"
                       % (userid, vdev_norm, result['overallRC'],
                          result['response']))
            rh.updateResults(result)

        rh.printSysLog("Exit VMCPHandler.delete_nic_for_guest, rc: %s"
                       % result['overallRC'])
        return result

    def uncouple_nic_for_guest(self, userid, vdev):
        """
        Uncouple a NIC from its vswitch on the active configuration of a
        target guest.
        First verifies:
          1. Whether the NIC exists ('QUERY NIC USERID <userid> <vdev>').
          2. Whether the NIC is coupled ('QUERY VSWITCH ALL DETAILS USERID ...').

        Equivalent command:
            vmcp "FOR <userid> CMD UNCOUPLE <vdev>"

        Input:
           userid - target virtual machine userid (str)
           vdev   - virtual device address, e.g. "1000" or "0600" (str)

        Output:
           dict with keys:
             overallRC          - 0 on success, non-zero on failure
             rc                 - 0 on success, non-zero on failure
             rs                 - 0
             errno              - 0
             nic_not_found      - True if NIC absent before UNCOUPLE (overallRC=1)
             already_uncoupled  - True if NIC already uncoupled (overallRC=0)
             response           - command output string
             strError           - error output string
        """
        rh = self._rh
        rh.printSysLog("Enter VMCPHandler.uncouple_nic_for_guest, "
                       "userid: %s vdev: %s" % (userid, vdev))

        vdev_norm = '%04X' % int(vdev, 16)
        # Step 1: Check if NIC exists on the guest
        verify = self._run(
            ['QUERY', 'NIC', 'USERID', userid, vdev_norm],
            tolerated=NIC_NOT_FOUND_PATTERN,
            output=True)
        if verify['overallRC'] != 0:
            # Query failed for an unexpected reason (e.g. privilege error)
            err_msg = verify.get('output', '') or verify.get('response', '')
            strError = ("QUERY NIC failed for %s %s, rc: %s"
                        % (userid, vdev_norm, verify['overallRC']))
            if err_msg:
                strError += ": %s" % err_msg.strip()
            return {
                'overallRC': verify['overallRC'],
                'rc': verify['overallRC'],
                'rs': 0,
                'errno': 0,
                'strError': strError,
                'response': verify.get('response', '')
            }

        if re.search(NIC_NOT_FOUND_PATTERN, verify['response']):
            rh.printSysLog(
                "VMCPHandler.uncouple_nic_for_guest verify: "
                "NIC %s absent for %s before UNCOUPLE"
                % (vdev_norm, userid))
            result = {
                'overallRC': 1,
                'rc': 1,
                'rs': 0,
                'errno': 0,
                'strError': verify['response'],
                'response': verify['response'],
                'nic_not_found': True
            }
            rh.updateResults(result)
            return result

        # Step 2: Check if NIC is coupled to any VSWITCH
        couple_info = self.is_nic_coupled(userid, vdev_norm)
        if couple_info['overallRC'] != 0:
            rh.printSysLog(
                "VMCPHandler.uncouple_nic_for_guest: QUERY VSWITCH failed")
            return couple_info

        if not couple_info['coupled']:
            rh.printSysLog("VMCPHandler.uncouple_nic_for_guest: "
                           "NIC %s for %s is already uncoupled"
                           % (vdev_norm, userid))
            return {
                'overallRC': 0,
                'rc': 0,
                'rs': 0,
                'errno': 0,
                'strError': '',
                'response': couple_info['response'],
                'already_uncoupled': True
            }

        # Step 3: Execute UNCOUPLE
        result = self._run_for(userid, "UNCOUPLE %s" % vdev_norm)
        if result['overallRC'] != 0:
            rh.printLn("ES",
                       "VMCPHandler.uncouple_nic_for_guest failed for "
                       "userid: %s vdev: %s rc: %s response: %s"
                       % (userid, vdev_norm, result['overallRC'],
                          result['response']))
            rh.updateResults(result)
            rh.printSysLog("Exit VMCPHandler.uncouple_nic_for_guest, rc: %s"
                           % result['overallRC'])
            return result

        # Post-action verification: verify adapter is removed from VSWITCH table
        couple_verify = self.is_nic_coupled(userid, vdev_norm)
        if couple_verify['overallRC'] == 0 and not couple_verify['coupled']:
            rh.printSysLog("VMCPHandler.uncouple_nic_for_guest verify: "
                           "NIC %s for %s confirmed uncoupled"
                           % (vdev_norm, userid))
        else:
            if couple_verify['overallRC'] != 0:
                strError = couple_verify['strError']
            else:
                strError = ("NIC %s still coupled after UNCOUPLE"
                            % vdev_norm)
            rh.printLn("ES",
                       "VMCPHandler.uncouple_nic_for_guest verify "
                       "failed for userid: %s vdev: %s: %s"
                       % (userid, vdev_norm, strError))
            result = {
                'overallRC': 2,
                'rc': 2,
                'rs': 0,
                'errno': 0,
                'strError': strError,
                'response': '',
                'nic_not_uncoupled': True
            }
            rh.updateResults(result)

        rh.printSysLog("Exit VMCPHandler.uncouple_nic_for_guest, rc: %s"
                       % result['overallRC'])
        return result


# QUERY ALLOC is IBM-defined privilege class D (Spooling Operator).
# A user who lacks that class does not get a dedicated authorization
# message: CP treats the unauthorized option as invalid and replies
# HCP003E Invalid option.  HCP013E (conflicting option) and HCP1002E
# (volume identifier does not exist) are other QUERY ALLOC errors.
# Any HCPnnnE message is treated as a rejected command.  General users
# typically have only class G.  Sites can reassign classes with
# MODIFY COMMAND.
_HCP_MESSAGE = re.compile(r'HCP[A-Z0-9]*\d{3,4}[EIW]', re.IGNORECASE)

# vmcp's default 8 KB buffer truncates any response larger than the
# buffer (vmcp prints the first part, writes a truncation message to
# stderr, and exits with rc 2).  --buffer=256K avoids that for large
# QUERY ALLOC reports (vmcp accepts 4K-1M).
_ALLOC_BUFFER = "--buffer=256K"
# QUERY ALLOC answers at once on a healthy system, but getHost holds the
# host-info cache lock while both QUERY ALLOC calls run, so a hung vmcp
# would block every host-info call.  With 5 seconds per call the lock is
# held for 10 seconds at most.  The fields are optional: after a timeout
# they are null until the cache expires ([monitor] cache_interval).
_ALLOC_VMCP_TIMEOUT_SECONDS = 5
_MAX_ALLOC_CHARS = 256 * 1024
_MAX_ALLOC_LINES = 4096

# z/VM 7.3/7.4 abbreviate large QUERY ALLOC counts (nnnnK, nnnnM, ...).
# IBM docs do not state the base.  Observed output matches 1024:
# 10,016 cylinders (1,802,880 pages) is shown as 1761K.  Abbreviated
# values are rounded.
_ALLOC_SUFFIX = {
    '': 1,
    'K': 1024,
    'M': 1024 ** 2,
    'G': 1024 ** 3,
    'T': 1024 ** 4,
    'P': 1024 ** 5,
}
_ALLOC_COUNT = re.compile(r'^(\d+(?:\.\d+)?)([KMGTP])?$', re.IGNORECASE)
_ALLOC_PERCENT = re.compile(r'^(\d+(?:\.\d+)?)%$')
_ALLOC_VOLID = re.compile(r'^[A-Z0-9@#$]{1,6}$', re.IGNORECASE)
_ALLOC_RDEV = re.compile(r'^[0-9A-F]{1,4}$', re.IGNORECASE)
_ALLOC_FLAGS = {'DR', 'D', 'ACT', 'DUMP', 'SHARED'}
_ALLOC_SUMMARY = {'SUMMARY', 'USABLE', 'DRAINING'}


def _alloc_count(token):
    """Return an int page count, or None when the token is not one."""
    if token == '-':
        return None
    match = _ALLOC_COUNT.match(token)
    if not match:
        return None
    number = match.group(1)
    value = float(number) if '.' in number else int(number)
    suffix = (match.group(2) or '').upper()
    try:
        return int(value * _ALLOC_SUFFIX[suffix])
    except OverflowError:
        # A decimal too long for a float becomes inf.
        return None


def _alloc_percent(token):
    """Return an int percent, or None."""
    if not token or token == '-':
        return None
    match = _ALLOC_PERCENT.match(token)
    if not match:
        return None
    try:
        return int(float(match.group(1)))
    except OverflowError:
        # A decimal too long for a float becomes inf.
        return None


def _alloc_is_exact(token):
    """True when a count token is a plain integer, not abbreviated."""
    match = _ALLOC_COUNT.match(token)
    return bool(match and not match.group(2) and '.' not in match.group(1))


def _alloc_rounds_to(exact, token):
    """True when exact is within one unit of the abbreviated token.

    CP rounds abbreviated counts, so 5,007,000 pages may be shown as
    4890K (5,007,360).  A plain token must match exactly.
    """
    value = _alloc_count(token)
    if value is None:
        return False
    unit = _ALLOC_SUFFIX[(_ALLOC_COUNT.match(token).group(2) or '').upper()]
    return abs(exact - value) < unit


def _exact_extent_sums(volumes, exact_flags, total_token, used_token):
    """Exact total and used from the extents, in place of a rounded SUMMARY.

    Returns (total, used), or None to keep the SUMMARY values.  The sums
    are used only when SUMMARY is abbreviated, every extent that counts
    is exact, there is no SHARED extent (SUMMARY may or may not include
    another SSI member's spool), and the sums round to SUMMARY, so a line
    the parser did not recognize cannot lower the totals.
    """
    if _alloc_is_exact(total_token) and _alloc_is_exact(used_token):
        return None
    total = 0
    used = 0
    counted = False
    for extent, exact in zip(volumes, exact_flags):
        if extent["shared"]:
            return None
        if extent["not_found"]:
            continue
        if not exact:
            return None
        total += extent["total"]
        used += extent["used"]
        counted = True
    if not counted:
        return None
    if not (_alloc_rounds_to(total, total_token) and
            _alloc_rounds_to(used, used_token)):
        return None
    return total, used


def _split_alloc_flags(parts):
    """Split a QUERY ALLOC data line into value tokens and flag words."""
    data = list(parts)
    flags = []
    if (len(data) >= 2 and data[-2].upper() == 'NOT' and
            data[-1].upper() == 'FOUND'):
        flags.append('NOT_FOUND')
        data = data[:-2]
    while data and data[-1].upper() in _ALLOC_FLAGS:
        flags.append(data[-1].upper())
        data.pop()
    return data, flags


def _alloc_extent(volid, rdev, fields, flags):
    """Build one extent dict from the six value columns."""
    return {
        "volid": volid or "",
        "rdev": rdev or "",
        "extent_start": _alloc_count(fields[0]),
        "extent_end": _alloc_count(fields[1]),
        "total": _alloc_count(fields[2]),
        "used": _alloc_count(fields[3]),
        "high": _alloc_count(fields[4]),
        "percent_used": _alloc_percent(fields[5]),
        "draining": ('DR' in flags or 'D' in flags),
        "active": 'ACT' in flags,
        "dump": 'DUMP' in flags,
        "shared": 'SHARED' in flags,
        "not_found": 'NOT_FOUND' in flags,
    }


def _alloc_totals(total, used, percent):
    """Fill available, and percent when CP did not print one."""
    available = None
    if total is not None and used is not None:
        available = total - used
        if available < 0:
            available = 0
        if percent is None and total > 0:
            percent = (used * 100) // total
        elif percent is None:
            percent = 0
    return {
        "total": total,
        "used": used,
        "available": available,
        "percent_used": percent,
    }


def parse_alloc_response(text):
    """Parse z/VM 7.3/7.4 QUERY ALLOC PAGE or QUERY ALLOC SPOOL output.

    Response 2 in the CP Commands reference is a header, one line per
    extent, then SUMMARY / usable / DRAINING totals.  volid and rdev are
    repeated on every extent when the command is issued through vmcp
    (DIAGNOSE X'08' into a buffer) and omitted on continuation lines
    otherwise.  Counts may carry a K/M/G/T/P suffix.

    Returns a dict with total, used, available, percent_used and volumes,
    or None when the text is empty, an HCPxxx error, or not recognizable.
    total and used come from SUMMARY; when SUMMARY is abbreviated and
    the extents are exact, from the exact extent sums instead (see
    _exact_extent_sums).  percent_used is always the SUMMARY value.
    Text that is not recognizable does not raise; an exception from here
    is a bug, and _query_alloc logs it.
    """
    if not text or not text.strip():
        return None
    if len(text) > _MAX_ALLOC_CHARS:
        return None
    if _HCP_MESSAGE.search(text):
        return None

    lines = text.splitlines()
    if len(lines) > _MAX_ALLOC_LINES:
        return None

    summary = None
    volumes = []
    # Whether each extent's total and used were printed without
    # abbreviation, for _exact_extent_sums.
    exact_flags = []
    current_volid = ""
    current_rdev = ""

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        data, flags = _split_alloc_flags(parts)
        # A row with a volume label, a device number and six values is
        # an extent, even for a volume labeled USABLE (a valid label).
        extent_row = (len(data) >= 8 and _ALLOC_VOLID.match(data[0]) and
                      _ALLOC_RDEV.match(data[1]))
        first = parts[0].upper()
        if not extent_row and (first in ('EXTENT', 'VOLID') or
                               first.startswith('-')):
            continue
        if not extent_row and first in _ALLOC_SUMMARY:
            counts = []
            tokens = []
            percent = None
            for token in parts[1:]:
                if token.endswith('%'):
                    percent = _alloc_percent(token)
                else:
                    count = _alloc_count(token)
                    if count is not None:
                        counts.append(count)
                        tokens.append(token)
            if len(counts) >= 2 and summary is None and first == 'SUMMARY':
                summary = (counts[0], counts[1], percent, tokens[0], tokens[1])
            continue

        if extent_row:
            current_volid = data[0]
            current_rdev = data[1]
            fields = data[2:8]
        elif len(data) >= 6 and (data[0] == '-' or
                                 _alloc_count(data[0]) is not None):
            fields = data[0:6]
        else:
            continue
        volumes.append(_alloc_extent(
            current_volid, current_rdev, fields, flags))
        exact_flags.append(_alloc_is_exact(fields[2]) and
                           _alloc_is_exact(fields[3]))

    if summary is not None:
        total, used, percent, total_token, used_token = summary
        exact = _exact_extent_sums(volumes, exact_flags,
                                   total_token, used_token)
        if exact is not None:
            total, used = exact
        totals = _alloc_totals(total, used, percent)
    else:
        total = 0
        used = 0
        summed = False
        incomplete = False
        for extent in volumes:
            if extent["shared"] or extent["not_found"]:
                continue
            if extent["total"] is None or extent["used"] is None:
                # An extent CP did not mark shared or not-found, but whose
                # counts did not parse, must not be dropped from a sum that
                # is then reported as the host total.
                incomplete = True
                continue
            total += extent["total"]
            used += extent["used"]
            summed = True
        if incomplete:
            totals = _alloc_totals(None, None, None)
        elif summed:
            totals = _alloc_totals(total, used, None)
        elif volumes and all(item["not_found"] for item in volumes):
            totals = _alloc_totals(0, 0, 0)
        elif volumes:
            totals = _alloc_totals(None, None, None)
        else:
            return None

    totals["volumes"] = volumes
    return totals
