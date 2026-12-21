#!/bin/bash
#  Copyright Contributors to the Feilong Project.
#  SPDX-License-Identifier: Apache-2.0

# Copyright 2017 IBM Corp.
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

# Upgrade the IUCV server with the files that iucvclnt sent:
# /usr/bin/iucvserv.new and iucvserd.service.new.
#
# The old server runs this script as the ExecReload= command of
# iucvserd.service, then exits. So the script must not wait for a job of
# iucvserd.service (systemctl start, restart or stop without --no-block):
# that job would wait for the reload, which waits for the script, until the
# reload times out. It replaces the files, queues a restart, and exits.

log() {
    logger -t iucvupgrade "$*"
}

# Get linux version
# RHEL rebuilds such as AlmaLinux or Rocky Linux have "rhel" in ID_LIKE
. /etc/os-release
case " $ID $ID_LIKE " in
    *" sles "*|*" suse "*) unit_dir=/usr/lib/systemd/system ;;
    *) unit_dir=/lib/systemd/system ;;
esac

serv=/usr/bin/iucvserv
unit=$unit_dir/iucvserd.service

# Servers up to version 0.0.0.1 take RHEL x.6 and its rebuilds for RHEL 6:
# they store the systemd unit as /etc/init.d/iucvserd.new, and run this
# script directly instead of reloading iucvserd.service.
if [ -f /etc/init.d/iucvserd.new ]; then
    mv -f /etc/init.d/iucvserd.new "$unit.new"
fi

# A new server that does not start (for example, built against a newer C
# library than the one of this system) would cut the IUCV access to the
# guest: keep the current server then.
if "$serv.new" --version >/dev/null 2>&1; then
    log "Upgrading the IUCV server to version $("$serv.new" --version)"
    cp -p "$serv" "$serv.old" && mv -f "$serv.new" "$serv" ||
        log "Failed to replace $serv"
    if [ -f "$unit.new" ]; then
        cp -p "$unit" "$unit.old" && mv -f "$unit.new" "$unit" ||
            log "Failed to replace $unit"
    fi
else
    log "The new IUCV server does not start on this system, keeping the current one"
    rm -f "$serv.new" "$unit.new"
fi

# The old server exits after this script: start the server again in any case
systemctl daemon-reload
systemctl --no-block restart iucvserd.service
exit 0
