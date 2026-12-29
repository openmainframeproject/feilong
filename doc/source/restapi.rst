..
 Copyright Contributors to the Feilong Project.
 SPDX-License-Identifier: CC-BY-4.0

RESTful APIs
************

This is a reference for the Feilong RESTful API.

Response Data Definition
========================

The following table gives a reference of general response data definition
of each Feilong RESTful API. In case of encountering an error,
those information will be helpful to report bug/issue.

.. restapi_parameters:: parameters.yaml

  - overallRC: ret_overallrc
  - rc: ret_rc
  - rs: ret_rs
  - errmsg: ret_errmsg
  - modID: ret_modID
  - output: ret_output

The following detail API description will only cover ``output`` part as
it's different for each API.
(This document is a beta version now)

Version
=======

Lists version of this API.

Get Feilong version
-------------------

**GET /**

* Request:

  No parameters needed.

* Response code:

  HTTP status code 200 on success.

* Response contents:

  Return the version of the Feilong API.

.. restapi_parameters:: parameters.yaml

  - output : ret_output
  - api_version: api_version_sdk
  - min_version: min_version_sdk
  - max_version: max_version_sdk
  - version: version_sdk

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_version.tpl
   :language: javascript

Token
=====

Management of authentication token.

Create token
------------

**POST /token**

Get a valid token to perform further requests by using an admin token,
which you can think as a combination of username and password.

* Request:

.. restapi_parameters:: parameters.yaml

  - X-Admin-Token: token_admin

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - X-Auth-Token: auth_token

* Response sample:

  Please refer to :ref:`TokenUsage` to get more details.

SMAPI Health
============

Check health of SMAPI layer used by Feilong.

Report health of SMAPI
----------------------

**GET /smapi_health**

Get health status of SMAPI.

* Request:

  None

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: smapi_health_report
  - totalSuccess: totalSuccess
  - totalFail: totalFail
  - lastSuccess: lastSuccess
  - lastFail: lastFail
  - continuousFail: continuousFail
  - healthy: healthy

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_smapi_health.tpl
   :language: javascript

* Note:

  Old API call **GET /smapi-healthy** is deprecated.

Guest(s)
========

Management of z/VM guests and their peripherals.

List guests
-----------

**GET /guests**

List names of all guests managed by Feilong (created or registered), regardless of their current
power state.

This includes guests added to the Feilong database via creation or registration, even if they
are powered off.

* Request:

  None

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guest_list

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guests_list.tpl
   :language: javascript

Create guest
------------

**POST /guests**

Create a VM in z/VM.

* Request:

.. restapi_parameters:: parameters.yaml

  - guest: guest_dict
  - userid: userid_create
  - vcpus: guest_vcpus
  - memory: guest_memory
  - user_profile: user_profile_guest
  - disk_list: disk_list_guest
  - size: size_disk
  - format: format_disk
  - is_boot_disk: is_boot_disk
  - vdev: add_mdisk_disk_vdev
  - disk_pool: disk_pool_guest
  - max_cpu: guest_max_cpu
  - max_mem: guest_max_mem
  - ipl_from: guest_ipl_from
  - ipl_param: guest_ipl_param
  - ipl_loadparam: guest_ipl_loadparam
  - dedicate_vdevs: guest_dedicate_vdevs
  - loaddev: guest_loaddev
  - account: guest_account
  - comments: guest_comment_list
  - logon_by: guest_logon_by


* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_create.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

  If guest creation fails (for example, due to a database or minidisk error),
  the newly created user directory entry and database record are rolled back
  so no half-created guest is left behind.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: disk_list_output
  - vdev: vdev_disk
  - size: size_output
  - format: format_disk
  - is_boot_disk: is_boot_disk
  - disk_pool: disk_pool_output

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_disk_output.tpl
   :language: javascript

Get guest minidisks info
------------------------

**GET /guests/{userid}/disks**

List characteristics of all disks of a guest.

* Request:

  None

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - minidisks: minidisks_guest
  - vdev: get_mdisk_disk_vdev
  - rdev: rdev_disk
  - access_type: access_type
  - device_size: size_no_unit
  - device_units: device_units
  - volume_label: volume_label

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_disk_info_output.tpl
   :language: javascript

Guest add disks
---------------

**POST /guests/{userid}/disks**

Add disks to a guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - disk_info: disk_info
  - disk_list: disk_list_guest
  - size: size_disk
  - format: format_disk
  - is_boot_disk: is_boot_disk
  - vdev: add_mdisk_disk_vdev
  - disk_pool: disk_pool_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_add_disks.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.
  HTTP status code 404 if the disk pool does not exist.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: disk_list_output
  - vdev: vdev_disk
  - size: size_output
  - format: format_disk
  - is_boot_disk: is_boot_disk
  - disk_pool: disk_pool_output

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_disk_output.tpl
   :language: javascript

Guest configure disks
---------------------

**PUT /guests/{userid}/disks**

Configure additional disks for a guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - disk_info: disk_info
  - disk_list: additional_disk_guest
  - vdev: disk_vdev
  - format: format_disk_required
  - mntdir: disk_mountpoint

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_config_disks.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No Response

Guest delete disks
------------------

**DELETE /guests/{userid}/disks**

Delete disks from a guest in shutdown state.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - vdev_info: vdev_info
  - vdev_list: disk_vdev_list

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_delete_disks.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No Response

.. note::

  Not support delete disks when guest is active

Attach volume
-------------

**POST /guests/volumes**

Attach a volume to a VM in z/VM.

* Request:

.. restapi_parameters:: parameters.yaml

  - info: volume_info
  - connection: volume_conn
  - assigner_id: assigner_id
  - zvm_fcp: fcp_list
  - fcp_template_id: fcp_template_id
  - target_wwpn: volume_wwpn
  - target_lun: volume_lun
  - os_version: guest_os_version
  - multipath: guest_multipath
  - mount_point: mount_point
  - is_root_volume: root_volume
  - do_rollback: do_rollback

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_volume_attach.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No Response

* Note:

  If multipath is requested, multipath software must be installed on the guest,
  and multipathd service must be running, for this method to work.

Detach volume
-------------

**DELETE /guests/volumes**

Detach a volume from a VM in z/VM.

* Request:

.. restapi_parameters:: parameters.yaml

  - info: volume_info
  - connection: volume_conn
  - assigner_id: assigner_id
  - zvm_fcp: fcp_list
  - target_wwpn: volume_wwpn
  - target_lun: volume_lun
  - os_version: guest_os_version
  - multipath: guest_multipath
  - mount_point: mount_point
  - is_root_volume: root_volume
  - update_connections_only: update_connections_only
  - do_rollback: do_rollback

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_volume_detach.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No Response

Get guests stats including CPU and memory
-----------------------------------------

**GET /guests/stats**

Get guests CPU and memory information.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: userid_list_guest

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: stats_guest
  - guest_cpus: guest_cpus
  - used_cpu_time_us: used_cpu_time_us
  - elapsed_cpu_time_us: elapsed_cpu_time_us
  - min_cpu_count: min_cpu_count
  - max_cpu_limit: max_cpu_limit
  - samples_cpu_in_use: samples_cpu_in_use
  - samples_cpu_delay: samples_cpu_delay
  - used_mem_kb: used_mem_kb
  - max_mem_kb: max_mem_kb
  - min_mem_kb: min_mem_kb
  - shared_mem_kb: shared_mem_kb
  - total_memory: total_memory
  - available_memory: available_memory
  - free_memory: free_memory

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guests_get_stats.tpl
   :language: javascript

Get guests interface stats
--------------------------

**GET /guests/interfacestats**

Get guests network interface statistics.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: userid_list_guest

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guest_vnics
  - vswitch_name: vswitch_name_opt
  - nic_vdev: nic_interface
  - nic_fr_rx: nic_fr_rx
  - nic_fr_tx: nic_fr_tx
  - nic_fr_rx_dsc: nic_fr_rx_dsc
  - nic_fr_tx_dsc: nic_fr_tx_dsc
  - nic_fr_rx_err: nic_fr_rx_err
  - nic_fr_tx_err: nic_fr_tx_err
  - nic_rx: nic_rx
  - nic_tx: nic_tx

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guests_get_interface_stats.tpl
   :language: javascript

Get guests NIC info
-------------------

**GET /guests/nics**

Get guests NIC information, including userid, NIC number, vswitch, NIC id and comments.

A Network Express (NETH) PCIF recorded by ``POST /guests/{userid}/interface/ip``
(with a ``nic_id`` in ``guest_network``) is listed as well. Its ``interface``
is the PCIF as 8 hexadecimal digits, its ``comments`` is ``PCIF`` and its
``switch`` is ``null``, because a NETH NIC is not coupled to a vswitch.
Filtering by ``vswitch`` never returns it.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid_opt
  - nic_id: nic_id_opt
  - vswitch: vswitch_name_opt

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guests_nic_info
  - userid: nic_userid
  - interface: nic_interface
  - switch: vswitch_name_body
  - port: nic_port
  - comments: nic_comments

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guests_get_nic_info.tpl
   :language: javascript

Show guest definition
---------------------

**GET /guests/{userid}**

Get the user directory entry that was used to create the guest.

The password will appear in clear text.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: user_direct_guest

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get.tpl
   :language: javascript

Delete guest
------------

**DELETE /guests/{userid}**

Delete a guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No Response


Get guest power state from hypervisor
-------------------------------------

**GET /guests/{userid}/power_state_real**

Get power state of the guest from hypervisor directly,
no matter the guest is in zcc database or not.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: power_status_guest

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_power_state_real.tpl
   :language: javascript


Get guest info
--------------

**GET /guests/{userid}/info**

Get running information of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guest_info
  - max_mem_kb: guest_memory_kb_max
  - num_cpu: num_cpu_guest
  - cpu_time_us: cpu_time_us_guest
  - power_state: power_status_guest
  - mem_kb: guest_memory_kb
  - online_cpu_num: online_cpu_num_guest
  - os_distro: os_distro_guest
  - kernel_info: kernel_info_guest

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_info.tpl
   :language: javascript


Get guest OS info
-----------------

**GET /guests/{userid}/os_info**

Get operating system and kernel information of a virtual machine.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid


* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guest_os_info
  - os_distro: os_distro_guest
  - kernel_info: kernel_info_guest


* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_os_info.tpl
  :language: javascript


Get guest online CPU num
------------------------

**GET /guests/{userid}/online_cpu_num**

Get the number of online CPUs for the guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - online_cpu_num: guest_online_cpu_num

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_online_cpu_num.tpl
  :language: javascript

Get guest user direct
---------------------

**GET /guests/{userid}/user_direct**

Get the user directory info of the given userid from the hypervisor.

The password will be obfuscated.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: user_direct_guest

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_user_direct.tpl
   :language: javascript


Get guest adapters info
-----------------------

**GET /guests/{userid}/adapters**

Get adapters information of running guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: adapters_info_output
  - lan_owner: guest_userid
  - lan_name: vswitch_name
  - adapter_address: vdev_number
  - adapter_status: adapter_status
  - mac_address: mac_address
  - mac_ip_address: ip_address
  - mac_ip_version: ip_version

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_adapters_info.tpl
   :language: javascript

Create guest NIC
----------------

**POST /guests/{userid}/nic**

Create a virtual NIC on given guest.
The NIC is created in the z/VM system directory, but it is not configured
at the guest OS level.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - nic: nic_set_info
  - vdev: vdev_number_orNone
  - nic_id: nic_identifier
  - mac_addr: mac_address
  - active: active_flag

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_create_nic.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Create network interface
------------------------

**POST /guests/{userid}/interface**

Create one or more network interfaces on given guest.
The interfaces are created in the z/VM system directory, and configured after
the guest is started.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - interface: network_interface_info
  - os_version: guest_os_version
  - guest_networks: guest_networks_list
  - active: active_flag

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_create_network_interface.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Delete network interface
------------------------

**DELETE /guests/{userid}/interface**

Delete a network interface on given guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - interface: network_interface_info
  - os_version: guest_os_version
  - vdev: nic_interface
  - active: active_flag

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_delete_network_interface.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Configure network interface IP
------------------------------

**POST /guests/{userid}/interface/ip**

Configure the IP address and network settings for a Network Express (NETH)
interface on a running guest. The guest must be powered on and reachable
through IUCV, and the NETH PCI function (``pcif``) must already be attached
to the guest before this call is made.

.. warning::

   ``active`` has a different meaning here than in
   ``POST /guests/{userid}/interface``. There, ``active=true`` applies the
   configuration to the running guest without rebooting it. Here,
   ``active=true`` **reboots the guest**, which interrupts every workload
   running on it.

The operation punches the network configuration to the guest. By default
(``active`` is ``false``) it is applied the next time the guest boots. With
``active`` set to ``true`` the configuration is applied immediately and the
guest is rebooted.

**Which PCI function ID to pass**

``pcif`` is a single PCI function ID of 1 to 8 hexadecimal digits, for example
``00000110``. It is the function ID as seen by the guest (the ``function_id``
of the PCI device in the guest's sysfs), which is used to find the name of the
network interface to configure. This is **not** the same format as ``pcif`` of
``POST /guests``, which is ``<fid>:<vdev>`` and is written to the user
directory as ``COMMAND ATTACH PCIF <fid> * AS <vdev>``. For this API, pass the
virtual ``<vdev>`` part. It is also not necessarily the real function ID
returned as ``pcif`` by ``GET /host/pcif``, unless both are the same.

**Prerequisites**

* z/VM support for PCI functions, which is the same prerequisite as for
  ``GET /host/pcif``: z/VM 7.3 or later (or applicable APAR). This
  documentation does not list individual APAR numbers; check the z/VM
  documentation for the level that supports Network Express (NETH).
* The NETH PCI function is attached to the guest and the guest has already
  brought up the corresponding PCI device, so that it appears in the guest's
  sysfs with a network interface.
* The guest is powered on and reachable through IUCV.

**Behavior on failure**

* If the request is rejected before the guest is touched (invalid ``pcif`` or
  ``guest_network``, unsupported distribution, or no network interface found
  for ``pcif`` on the guest), nothing is punched and the guest is not
  modified.
* If the configuration cannot be punched to the guest, the API raises an error.
  The temporary files on the Feilong host are always removed.
* If applying the configuration fails when ``active=true`` (for example due to
  an IUCV communication error while running the command in the guest), the API
  raises an error and the guest is **not** rebooted. The punched doscript
  remains in the guest reader and may still be applied at the next boot.

Supported distributions: ``rhel7.x``, ``rhel8.x``,
``rhel9.x``, ``rhel10.x``, ``sles15.x``, ``sles16.x``, ``ubuntu20.x``,
``ubuntu22.x``, ``ubuntu24.x`` and ``ubuntu26.x``
(all case-insensitive). ``rhcos4.x`` is not supported by
this API and is rejected before the guest is modified.

.. note::

   ``rhel10.x``, ``sles16.x`` and ``ubuntu26.x`` are implemented but have
   **not been tested** with NETH interfaces on a real guest.
   ``sles12.x`` is not supported by this API and is not tested. It is not
   rejected either, so the API does not stop a request for it, and the
   resulting configuration is not guaranteed to work.

.. note::

   On ``rhel7.x`` and ``rhel8.x`` the configuration is written as an ``ifcfg``
   file in ``/etc/sysconfig/network-scripts/``. ``ifcfg`` files are deprecated
   on RHEL 9 and no longer read on RHEL 10, so on ``rhel9.x``,
   ``rhel10.x`` and ``sles16.x`` it is written as a NetworkManager keyfile,
   ``/etc/NetworkManager/system-connections/<interface>.nmconnection``, with
   mode ``0600``.

.. note::

   On SLES 15, configuring DNS sets ``NETCONFIG_DNS_STATIC_SERVERS`` in
   ``/etc/sysconfig/network/config``, replacing any value set there. It
   therefore changes the DNS servers of the **entire guest**, not only of the
   NETH interface. DNS servers configured for other interfaces through
   ``NETCONFIG_DNS_STATIC_SERVERS`` are lost.

**Relationship with Create network interface**

This API is independent of ``POST /guests/{userid}/interface``
(``guest_create_network_interface``). It does not create a NIC or a user
directory entry, and does not run ``znetconfig``. It only writes the
configuration file of the NETH interface found for ``pcif`` and, if
``guest_network`` has a ``nic_id``, records the ``pcif`` in the Feilong
switch table (see below). Use ``POST
/guests/{userid}/interface`` for virtual NICs coupled to a vswitch and this API
for NETH PCI functions. Do not use this API for a NIC created by
``POST /guests/{userid}/interface``. On ``ubuntu20.x`` and later, configure the
NETH interface after the virtual NICs, or call this API again afterwards,
because the first ``POST /guests/{userid}/interface`` on such a guest removes
the existing ``/etc/netplan/*.yaml`` files, including the NETH configuration
file ``60-neth-<interface>.yaml``.

**Recording of the NETH NIC (nic_id)**

If ``guest_network`` contains ``nic_id`` (the neutron port), the ``pcif`` is
recorded with that ``nic_id`` in the Feilong switch table, before the guest is
configured. If the configuration fails, the record written by this call is
removed again. If the ``pcif`` had been recorded with another ``nic_id``
before the call, that previous record is not restored: neither ``nic_id``
maps to the ``pcif`` any more, although the guest may still be configured as
before. Call this API again with the ``nic_id`` that should be recorded to
repair it.

* The ``pcif`` is stored as 8 uppercase hexadecimal digits (``110`` is stored
  as ``00000110``) with the comments ``PCIF`` and no vswitch (``switch`` is
  ``null``).
* The record is listed by ``GET /guests/nics`` (see `Get guests NIC info`_),
  with ``interface`` set to the 8-digit ``pcif``, ``comments`` set to
  ``PCIF`` and ``switch`` set to ``null``, so that the port can be mapped back
  to the ``pcif``.
* If the ``pcif`` is already recorded with the same ``nic_id``, nothing
  changes. If it is recorded with another ``nic_id``, it is reassigned to
  the new ``nic_id``: the old ``nic_id`` no longer maps to the ``pcif``.
* ``PUT /guests/{userid}/nic/{vdev}`` is skipped for such a ``pcif`` (see
  `Update guest NIC`_), and ``DELETE /guests/{userid}/nic/{vdev}`` only
  removes the record (see `Delete guest NIC`_).
* Without ``nic_id``, nothing is recorded.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - interface: network_interface_info
  - os_version: guest_os_version
  - guest_network: guest_network_info
  - pcif: pcif_function
  - active: active_flag_reboot

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_configure_network_interface_ip.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  The network configuration dict that was applied, identical to the
  ``guest_network`` object from the request body.

Attach PCI function to guest
-----------------------------

**POST /guests/{userid}/pcif**

Attach a Network Express (NETH) PCI function to a guest. The function is added
to the guest's user directory so it is attached automatically at every logon,
and if the guest is active, it is also attached to the running system.

**Prerequisites**

* z/VM 7.3 or later (or applicable APAR) with Network Express support.
* The PCI function is free (not attached to any other guest). Query the
  available functions with ``GET /host/pcif``.
* The Feilong BYOL has CP privilege class **B** to issue ``ATTACH PCIF``.
* The guest exists (HTTP 404 is returned otherwise).

**Behavior on failure**

* If the user directory update succeeds but the live ``ATTACH PCIF`` command
  fails (active attach only), the directory change is automatically reverted.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - info: pcif_attach_info
  - pcif: neth_pcif_id
  - active: active_flag

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_attach_pcif.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No output.

Detach PCI function from guest
-------------------------------

**DELETE /guests/{userid}/pcif**

Remove the network configuration file of a Network Express (NETH) interface
from the guest, detach the PCI function from the running guest (if active),
and remove the ``COMMAND ATTACH PCIF`` statement from the user directory.

.. note::

   ``active`` defaults to ``true``. With ``active=false``, the network
   configuration file cannot be removed from the guest because there is no
   running guest to reach, so only the PCI function is removed from the user
   directory. The file remains in the guest filesystem until the next manual
   cleanup or until the next ``POST /guests/{userid}/pcif`` followed by
   another detach with ``active=true``.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - info: pcif_detach_info
  - os_version: guest_os_version
  - pcif: neth_pcif_id
  - active: active_flag

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_detach_pcif.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No output.

Start guest
-----------

Start a guest.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_start_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_start_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Stop guest
----------

Stop a guest.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_stop_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_stop_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Softstop guest
--------------

Stop a guest gracefully, it will first shut down the OS on the VM, then stop the VM.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_softstop_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_softstop_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Pause guest
-----------

Pause a guest.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_pause_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_pause_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Unpause guest
-------------

Unpause a guest.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_unpause_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_unpause_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Reboot guest
------------

Reboot a guest, this will use 'reboot' command on the
given guest.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_reboot_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_reboot_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Reset guest
-----------

Reset a guest, this will first gracefully logoff the guest from
z/VM it is running on, then log on the guest and IPL.

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_reset_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_reset_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Get guest console output
------------------------

**POST /guests/{userid}/action**

Get console output of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_get_console_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_console_output_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  - output: console_output

.. note::

   In order to retrieve the console log from guest vm, you must add user direct
   statment "COMMAND SP CONS * START" to the profile that used to deploy guest
   vm, otherwise no console log collected for the guest vm.

Live migration of guest
-----------------------

**POST /guests/{userid}/action**

Live migrate guest in z/VM SSI cluster.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_live_migrate_guest
  - dest_zcc_userid: dest_zcc_userid
  - destination: lgr_destination
  - parms: lgr_parms
  - lgr_action: lgr_action

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_live_migrate.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

  HTTP status code 500 if the guest was migrated, but the authorization of
  ``dest_zcc_userid`` failed. In this case, do not send the request again:
  write the value of ``dest_zcc_userid`` to ``/etc/iucv_authorized_userid`` in the guest.

* Response contents:

Guest register
--------------

**POST /guests/{userid}/action**

Register guest to be managed by Feilong.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_register_guest
  - meta: guest_register_meta
  - net_set: guest_register_net_set
  - port: guest_register_port_macs

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_register.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Guest deregister
----------------

**POST /guests/{userid}/action**

Deregister guest to be managed by Feilong.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_deregister_guest

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_deregister.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Live resize CPUs of guest
-------------------------

**POST /guests/{userid}/action**

Live resize CPUs of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_live_resize_cpus_of_guest
  - cpu_cnt: cpu_cnt

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_live_resize_cpus_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. note::

   - Currently only increasing CPU count is supported, decreasing is not supported.
   - The guest to be live resized must be active and managed by Feilong.
   - If live resize finished successfully, both the active CPU number and the number of
     defined CPUs in user directory would be updated to the requested so that the CPU
     count would persist even after the guest is restarted.
   - If requested CPU count is smaller than the current active CPU count, then the API
     would return error immediately since lively decrease CPU count is not supported.
   - If requested CPU count is larger than the defined CPU number in user directory,
     this API would increase the CPU number in user directory to requested count.
     Otherwise, this API would decrease the CPU number in user directory to the requested
     count.
   - To live resize a guest, the guest must have maximum CPU count defined in user
     directory entry with "MACHINE ESA xx" where 'xx' is the maximum CPU count. The
     resize CPU count can't exceed the maximum CPU count.
   - For guests created by Feilong after version 1.2.0, the maximum CPU
     count is defined when the guest is created. The maximum CPU count is set by the configuration
     "user_default_max_cpu" in [zvm] section and can be overriden by the parameter "max_cpu" when
     creating the guest. e.g, the following configuration would define the default maximum CPU count
     as 64.

     .. code-block:: text

         [zvm]
         user_default_max_cpu=64

Resize CPUs of guest
--------------------

**POST /guests/{userid}/action**

Resize CPUs of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_resize_cpus_of_guest
  - cpu_cnt: cpu_cnt

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_resize_cpus_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. note::

   - Both increasing and decreasing CPU count are supported.
   - The target guest can be in either 'on' or 'off' status, the definition change would
     take into effects after logoff and re-logon (reset).

Live resize memory of guest
---------------------------

**POST /guests/{userid}/action**

Live resize memory of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_live_resize_mem_of_guest
  - size: mem_size

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_live_resize_mem_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. note::

   - Currently only increasing memory size is supported, decreasing is not supported.
   - The guest to be live resized must be active and managed by Feilong.
   - If live resize finished successfully, both the active memory and the initial memory
     defined in user directory would be updated to the requested size so that the change
     would persist even after the guest is restarted.
   - If requested memory size is smaller than the current active memory, then the API
     would return error immediately since lively decrease memory size is not supported.
   - If requested memory size is larger than the defined initial memory in user directory,
     this API would increase the initial memory defined in user directory to requested size.
     Otherwise, this API would decrease the memory in user directory to the requested
     size.
   - The resize memory size can't exceed the maximum memory defined in user directory.
   - The maximum memory size is defined when the guest is created. It is set by the configuration
     "user_default_max_memory" in [zvm] section and can be overriden by the parameter "max_mem" when
     creating the guest. For example, the following configuration would define the default maximum
     memory size as 64G.

     .. code-block:: text

         [zvm]
         user_default_max_memory=64g

Resize memory of guest
----------------------

**POST /guests/{userid}/action**

Resize memory of guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_resize_mem_of_guest
  - size: mem_size

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_resize_mem_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. note::

   - Both increasing and decreasing memory size are supported.
   - The target guest can be in either 'on' or 'off' status, the definition change would
     take into effects after logoff and re-logon (reset).

Deploy guest
------------

**POST /guests/{userid}/action**

After guest is created, deploy image onto the guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_deploy_guest
  - image: image_name
  - transportfiles: transportfiles
  - remotehost: remotehost_transportfiles
  - vdev: deploy_vdev
  - hostname: deploy_hostname
  - skipdiskcopy: deploy_skipdiskcopy

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_deploy_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Capture guest
-------------

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_capture_guest
  - image: image_name
  - capture_type: capture_type
  - compress_level: compress_level

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_capture_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Grow root volume of guest
-------------------------

**POST /guests/{userid}/action**

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - action: action_grow_root_volume_guest
  - os_version: guest_os_version

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_grow_root_volume_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

Get guest power state
---------------------

**GET /guests/{userid}/power_state**

Get power state of the guest.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid

* Response code:

  HTTP status code 200 on success.
  HTTP status code 404 if guest is not in zcc database
  or it is in zcc database but its user directory does not exist.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: power_status_guest

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_get_power_state.tpl
   :language: javascript

Update guest NIC
----------------

**PUT /guests/{userid}/nic/{vdev}**

Couple or uncouple NIC with vswitch on the guest.

.. note::

   If ``vdev`` is a Network Express (NETH) PCIF recorded for the guest (by
   ``POST /guests/{userid}/interface/ip`` with a ``nic_id`` in
   ``guest_network``), given as recorded in 8 hexadecimal digits (see
   ``interface`` in ``GET /guests/nics``), nothing is done: a NETH NIC has no
   vswitch definition, so there is nothing to couple or uncouple. The API
   still returns HTTP status code 200 with no response contents, so that the
   neutron agent, which couples and uncouples every port, keeps working. A
   REST client must not take the 200 as proof that the NIC is coupled to the
   vswitch. The skipped request is only logged by the SDK server.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - vdev: vdev_guest
  - info: couple_info
  - couple: couple_action
  - active: active_flag
  - vswitch: vswitch_name_body_opt
  - vlan_id: vlan_id

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_couple_uncouple_nic.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Delete guest NIC
----------------

**DELETE /guests/{userid}/nic/{vdev}**

Delete a NIC on the guest.

.. note::

   If ``vdev`` is a Network Express (NETH) PCIF recorded for the guest (by
   ``POST /guests/{userid}/interface/ip`` with a ``nic_id`` in
   ``guest_network``), pass the PCIF as recorded, in 8 hexadecimal digits
   (see ``interface`` in ``GET /guests/nics``). Only the record in the
   Feilong switch table is removed. The NETH device stays attached to the
   guest, and its user directory entry and the network configuration written
   inside the guest are not touched. ``active`` changes nothing for a
   recorded PCIF, except that ``active=true`` is rejected when the guest is
   powered off. A 4-digit ``vdev`` with the same numeric value as a recorded
   PCIF (for example ``0110`` and ``00000110``) is a different NIC and is
   never matched with it.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - vdev: vdev_guest
  - active: active_flag

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Rename guest
------------

**PUT /guests/{userid}/rename**

Rename a guest: the userid of the guest is changed in the z/VM user directory
(using DirMaint) and in the Feilong database (guests, switch and FCP tables).
The id, metadata and comments of the guest are kept, and the SMAPI namelist and
the vswitch authorization are updated with the new userid.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - new_userid: guest_new_userid

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_rename_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  A dictionary with the keys ``old_userid`` and ``new_userid``, in the
  ``output`` of the response.

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_rename_response.tpl
   :language: javascript

.. note::

   - This API requires APAR VM66893 (z/VM 7.4 CMS Feature Pack 6, PTF
     UM90596) to be applied on the z/VM system. The APAR applies to z/VM 7.4
     only. It adds the SMAPI API that renames a userid in the user directory.
   - On systems that use RACF, also see APAR VM66895 (z/VM 7.4 DirMaint
     Feature Pack 2): it fixes RACF profile properties not being retained when
     DirMaint renames a user with CHNGID.
   - The guest must be powered off, otherwise a 409 (conflict) error is returned.
   - The new userid must be 1-8 alphanumeric characters, otherwise the request
     is rejected with a 400 (bad request) error.
   - The new userid must not exist in the Feilong database nor on the z/VM
     system, and no switch or FCP record of the Feilong database may be left
     for it, otherwise a 409 (already exist) error is returned.
   - The vswitch authorization of the guest is moved to the new userid together
     with its user VLAN ids, promiscuous mode and OSD simulation setting. The
     port number of a port-based vswitch is not copied: the new userid gets a
     port assigned by CP, and a warning is written to the Feilong log. Check
     the port assignment of the guest after the rename.
   - The operation can not be undone, rename the guest again to revert it.
   - The SMAPI API behind this request, ``Image_Rename_DM``, renames only user
     and identity entries of the user directory (not PROFILE or SUBCONFIG
     entries), one name per call. SMAPI itself rejects a guest that is logged
     on (RC 400, RS 28) and a new name that is already defined (RC 400,
     RS 8). If the SMAPI call fails, nothing was changed.

**Partial failure**

The rename changes the z/VM user directory first, then the local databases
(guests, switch and FCP tables) and the vswitch authorization. These can not
be done in one transaction. If one of the local updates fails after the
directory was renamed, the guest is already renamed on the z/VM system and
the API returns HTTP status code 500 with ``rs`` 18. The ``errmsg`` names the
step that failed and lists the steps that were updated before it. The
remaining updates are skipped and **must be corrected manually**; the guest
folder and the SMAPI namelist are still updated. Do not retry the request
with the same userids: the guest does not exist any more under the old userid.

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_guest_rename_partial_failure_response.tpl
   :language: javascript


Host
====

Get guests list and information from the host (hypervisor) they are running on.

Get guests list
---------------

**GET /host/guests**

List names of all the guests on the host.

* Request:

  None

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: guest_list

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_get_guest_list.tpl
   :language: javascript

Get info from host (hypervisor) running on.

Get host info
-------------

**GET /host**

Get host information.

* Request:

  No parameters needed.

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: host_info

.. note::

   When ``use_smapi`` is False, host info also includes paging and spool
   allocation collected with ``QUERY ALLOC PAGE`` and ``QUERY ALLOC
   SPOOL``. Those CP commands require privilege class D on the guest
   that hosts Feilong. The new fields are:

   * ``paging_total``, ``paging_used``, ``paging_available``,
     ``paging_percent_used`` — paging-space pages from the CP SUMMARY
     line. When CP abbreviates the SUMMARY counts (for example
     ``4890K``) and every extent is exact, total and used are the exact
     sums of the extents instead; the percentage is always CP's.
     ``paging_available`` is total minus used.
   * ``paging_volumes`` — one dict per PAGE extent (``volid``, ``rdev``,
     ``extent_start``, ``extent_end``, ``total``, ``used``, ``high``,
     ``percent_used``, ``draining``, ``active``, ``dump``, ``shared``,
     ``not_found``).
   * ``spool_total``, ``spool_used``, ``spool_available``,
     ``spool_percent_used`` and ``spool_volumes`` — the same for SPOOL,
     except that the SUMMARY counts are kept when a SHARED extent is
     listed.

   Each count is null, and each volume list is null, when vmcp is
   unavailable, the guest lacks class D, or the output cannot be parsed.
   Host info still succeeds in that case. With ``use_smapi`` left at its
   default (True) the commands are not issued and the fields are null.

   Each command is ``vmcp --buffer=256K``. vmcp's default 8 KB buffer
   truncates any response larger than the buffer (vmcp prints the first
   part, writes a truncation message to stderr, and exits with rc 2).
   ``--buffer=256K`` avoids that for large QUERY ALLOC reports (vmcp
   accepts 4K-1M). The result, including a failure,
   is cached in the Feilong process for ``[monitor] cache_interval``
   (default 300 seconds). Callers should not poll ``GET /host`` faster
   than that interval if they need a new sample. There is no
   background refresh.

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_info.tpl
   :language: javascript

Get host disk pool info
-----------------------

**GET /host/diskpool**

Get disk pool information(or the free space among all volumes in the disk pool) on the host.

* Request:

.. restapi_parameters:: parameters.yaml

  - poolname: disk_pool
  - details: details

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - disk_available: disk_info_available
  - disk_total: disk_info_total
  - disk_used: disk_info_used

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_disk_info.tpl
   :language: javascript
.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_disk_details_info.tpl
   :language: javascript

Get host disk pool volume names
-------------------------------

**GET /host/diskpool_volumes**

Get volume list of the diskpool on the host.

* Request:

.. restapi_parameters:: parameters.yaml

  - poolname: disk_pool

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - diskpool_volumes: diskpool_volumes

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_disk_volumes.tpl
   :language: javascript

Get host volume info
--------------------

**GET /host/volume**

Get the volume info on the host.

* Request:

.. restapi_parameters:: parameters.yaml

  - volumename: volume

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - volume_type: volume_type
  - volume_size: volume_size

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_volume.tpl
   :language: javascript

Get host SSI cluster info
-------------------------

**GET /host/ssi**

Get the SSI(Single System Image) cluster information of the host.

* Request:

  No parameters needed.

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: host_ssi_info

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_ssi_info.tpl
   :language: javascript

Get host PCI function list
--------------------------

**GET /host/pcif**

Get the list of PCI functions (PCIFs) on the host, queried with the
``vmcp query pcif`` command.

.. note::

   * Minimum prerequisite: z/VM 7.3 or later (or applicable APAR) is required
     to support PCI functions.
   * The command runs through ``vmcp`` on the guest that hosts Feilong, so
     that guest must have privilege class B, which is required to run
     QUERY PCIF. If it does not, the ``vmcp`` command fails and this API
     returns an error.

* Request:

  No parameters needed.

* Response code:

  HTTP status code 200 on success. If the PCIF query fails, or if CP reports
  that no PCI function was found on the host, an error is returned instead of
  an empty list.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: host_pcif_list
  - pcif: pcif_id
  - status: pcif_status
  - userid: pcif_userid
  - state: pcif_state
  - type: pcif_type

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_pcif_list.tpl
   :language: javascript

Get host events
---------------

**GET /host/events**

Get the z/VM guest logon and logoff events of the host. The events are
collected by the sdkserver, so a consumer does not have to poll the power
state of every guest. With ``timeout`` the request is a long poll: it
returns as soon as an event is available.

Call it first without ``since`` to get ``last_seq``, then call it again with
the ``last_seq`` of the previous response.

.. note::

   * Only guest logon (power on) and logoff (power off) events are provided.
   * Events are kept in memory only. ``missed`` is true when events may have
     been lost, the caller must then resynchronize, for example by querying
     the power state of its guests, and continue with the returned
     ``last_seq``. ``missed`` is true:

     * after an sdkserver restart;
     * when the caller falls behind the buffer;
     * after a restart of the event collection process (``smcli``) by the
       sdkserver;
     * after the z/VM (SMAPI) event subscription was lost and established
       again;
     * when an event could not be queued by the event collection process.

   * ``active`` is true only while the event subscription to z/VM is
     established. If it is false, events are not being collected and the
     caller must fall back to querying the power state. The sdkserver retries
     in the background, ``active`` becomes true again and ``missed`` is true
     in the next response.
   * The sdkserver starts the event collection when it starts. Right after the
     start, ``active`` can still be false for a few seconds until the
     subscription is established, the caller should then ask again.
   * While ``active`` is false, a request with ``timeout`` still waits for
     its timeout (or for ``missed`` to become true), so a client which loops
     on long polls does not overload the server. A client which does not use
     ``timeout`` should wait a few seconds between two requests.
   * Each request with ``timeout`` occupies one sdkserver worker thread
     (``max_worker_count``) and one web server thread for up to 30 seconds.
     Use one long polling consumer per client and size the web server
     threads accordingly, see :ref:`Configure Apache`.
   * Only one consumer of ``smcli Event_Subscribe`` is supported per Feilong
     VM: the sdkserver. Do not run ``smcli Event_Subscribe`` by hand and do
     not call ``host_get_events`` of the Python API from another process than
     the sdkserver, this is not prevented by a lock.
   * The way the sdkserver collects the events (the ``smcli Event_Subscribe``
     command) is internal and not stable. It is not part of this API.

* Request:

.. restapi_parameters:: parameters.yaml

  - since: events_since
  - timeout: events_timeout

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: host_events

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_host_events.tpl
   :language: javascript

Image(s)
========

Lists, creates, shows details for, updates, and deletes images.

List images
-----------

**GET /images**

Get the list of image info in image repository.

* Request:

.. restapi_parameters:: parameters.yaml

  - imagename: imagename

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: image_info
  - imagename: image_name
  - imageosdistro: guest_os_version
  - checksum: image_checksum
  - disk_size_units: root_disk_size_image
  - image_size_in_bytes: physical_disk_size_image
  - type: image_type
  - comments: image_comments
  - last_access_time: last_access_time

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_image_query.tpl
   :language: javascript

Create image
------------

**POST /images**

Import an image into image repository

* Request:

.. restapi_parameters:: parameters.yaml

  - image: image_dict
  - image_name: image_name
  - url: image_import_url
  - image_meta: image_metadata
  - remote_host: remotehost_image_import

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_image_create_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Export image
------------

**PUT /images/{name}**

Export the image to the specified location.

* Request:

.. restapi_parameters:: parameters.yaml

  - name: image_name_path
  - location: image_export_location
  - dest_url: image_export_url
  - remote_host: remotehost_image_export

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_image_export_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: export_image_dict

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_image_export_res.tpl
   :language: javascript

Get root disk size of image
---------------------------

**GET /images/{name}/root_disk_size**

Get the root disk size of the image.

* Request:

.. restapi_parameters:: parameters.yaml

  - name: image_name_path

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: root_disk_size_image

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_image_get_root_disk_size.tpl
   :language: javascript

Delete image
------------

**DELETE /images/{name}**

Delete an image.

* Request:

.. restapi_parameters:: parameters.yaml

  - name: image_name_path

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

VSwitch(es)
===========

Management of virtual switches.

Create vswitch
--------------

**POST /vswitches**

Create a new vswitch.

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name_body
  - rdev: rdev_vswitch
  - controller: controller_vswitch
  - connection: connection_vswitch
  - network_type: network_type_vswitch
  - router: router_vswitch
  - vid: vid_vswitch
  - port_type: port_type_vswitch
  - gvrp: gvrp_vswitch
  - queue_mem: queue_mem_vswitch
  - native_vid: native_vid_vswitch
  - persist: persist_option_vswitch

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_create.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

List vswitches
--------------

**GET /vswitches**

Get the list of vswitch name on the host

* Request:

  No parameter needed.

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: vswitch_list

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_get.tpl
   :language: javascript

Get vswitch details
-------------------

**GET /vswitches/{name}**

Get the details of a vswitch

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: vswitch_details

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_query.tpl
   :language: javascript

Grant user to vswitch
---------------------

**PUT /vswitches/{name}**

Grant an user to access vswitch

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name
  - vswitch: vswitch_info
  - grant_userid: grant_userid

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_update_req.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Revoke user from vswitch
------------------------

**PUT /vswitches/{name}**

Revoke the user access from vswitch

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name
  - vswitch: vswitch_info
  - revoke_userid: grant_userid

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_update_revoke.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Set user VLAN id to vswitch
---------------------------

**PUT /vswitches/{name}**

Set VLAN id for user when connecting to the vswitch

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name
  - vswitch: vswitch_info
  - user_vlan_id: user_vlan_id
  - userid: grant_userid
  - vlanid: vlan_id

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_vswitch_set_vlan.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Delete vswitch
--------------

**DELETE /vswitches/{name}**

Delete a vswitch by using given name.

* Request:

.. restapi_parameters:: parameters.yaml

  - name: vswitch_name

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Get vswitch info
----------------

**GET /vswitch**

Get vswitch information based on port id.
Returns one entry per connected NIC.

* Request:

.. restapi_parameters:: parameters.yaml

  - portid: port_id

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

   - userid: nic_userid
   - interface: nic_interface
   - switch: vswitch_name_body
   - port: port_id
   - comments: nic_comments

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_get_switch_record.tpl
   :language: javascript

Volume(s)
=========

Handling of volumes and FCP devices.

Refresh volume bootmap info
---------------------------

**PUT /volumes/volume_refresh_bootmap**

Refresh a volume's bootmap info.

* Request:

.. restapi_parameters:: parameters.yaml

  - fcpchannel: fcp_list
  - wwpn: wwpn_list
  - lun: lun
  - transportfiles: transportfiles
  - guest_networks: guest_networks

* Request sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_refresh_bootmap.tpl
   :language: javascript

* Response code:

  HTTP status code 200 on success.

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_refresh_bootmap_response.tpl
   :language: javascript

Get volume connector
--------------------

**GET /volumes/conn/{userid}**

Get volume connector for a given userid.

* Request:

.. restapi_parameters:: parameters.yaml

  - userid: guest_userid
  - reserve: fcp_reserve
  - fcp_template_id: fcp_template_id
  - storage_provider: storage_provider
  - pchid_info: pchid_info

* Response code:

  HTTP status code 200 on success.

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_get_volume_connector.tpl
   :language: javascript

Create FCP template
-------------------

**POST /volumes/fcptemplates**

Create a FCP multipath template.

* Request:

.. restapi_parameters:: parameters.yaml

   - name: fcp_template_name
   - description: fcp_template_description
   - fcp_devices: fcp_template_fcp_devices
   - host_default: fcp_template_host_default
   - storage_providers: fcp_template_storage_providers
   - min_fcp_paths_count: fcp_template_min_fcp_paths_count

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

   - fcp_template: fcp_template
   - id: fcp_template_id
   - name: fcp_template_name
   - description: fcp_template_description_output
   - host_default: fcp_template_host_default_output
   - storage_providers: fcp_template_storage_providers_output
   - min_fcp_paths_count: fcp_template_min_fcp_paths_count_output

Delete FCP template
-------------------

**DELETE /volumes/fcptemplates/{template_id}**

Delete a FCP multipath template.

* Request:

.. restapi_parameters:: parameters.yaml

   - template_id: fcp_template_id_path

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Get FCP templates
-----------------

**GET /volumes/fcptemplates**

Get a list of FCP templates.

* Request:

.. restapi_parameters:: parameters.yaml

   - template_id_list: template_id_list
   - assigner_id: userid_in_params
   - default_sp_list: default_sp_list
   - host_default: host_default

* Request sample:

.. code-block:: text

   https://<feilong_fqdn>/volumes/fcptemplates?template_id_list=[
     "45c1d1be-a437-11ef-be87-e1b40fa110c4","4982739c-a457-11ef-be87-e1b40fa110c4"]

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

   - name: fcp_template_name
   - id: fcp_template_id
   - description: fcp_template_description_output
   - host_default: fcp_template_host_default_output
   - sp_default: fcp_template_sp_default
   - min_fcp_paths_count: fcp_template_min_fcp_paths_count_output
   - cpc_sn: cpc_sn
   - cpc_name: cpc_name
   - lpar: lpar
   - hypervisor_hostname: hypervisor_hostname
   - pchids: pchids

Edit FCP template
-----------------

**PUT /volumes/fcptemplates/{template_id}**

Change some values in an existing FCP template.

* Request:

.. restapi_parameters:: parameters.yaml

   - template_id: fcp_template_id_path
   - name: fcp_template_name_optional
   - description: fcp_template_description
   - fcp_devices: fcp_template_fcp_devices
   - host_default: fcp_template_host_default
   - default_sp_list: fcp_template_default_sp_list
   - min_fcp_paths_count: fcp_template_min_fcp_paths_count

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Get FCP templates details
-------------------------

**GET /volumes/fcptemplates/detail**

Get more information about FCP templates, including raw data and/or statistics.

* Request:

.. restapi_parameters:: parameters.yaml

   - template_id_list: template_id_list
   - raw: get_raw_data
   - statistics: get_statistics_data
   - sync_with_zvm: sync_with_zvm

* Request sample:

.. code-block:: text

   https://<feilong_fqdn>/volumes/fcptemplates?template_id_list=[
     "45c1d1be-a437-11ef-be87-e1b40fa110c4","4982739c-a457-11ef-be87-e1b40fa110c4"]&
     statistics=true

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

   - id: fcp_template_id
   - name: fcp_template_name
   - description: fcp_template_description_output
   - host_default: fcp_template_host_default_output
   - storage_providers: fcp_template_storage_providers_output
   - min_fcp_paths_count: fcp_template_min_fcp_paths_count_output
   - raw: fcp_details_raw
   - statistics: fcp_details_statistics
   - cpc_sn: cpc_sn
   - cpc_name: cpc_name
   - lpar: lpar
   - hypervisor_hostname: hypervisor_hostname
   - pchids: pchids

Get FCP usage
-------------

**GET /volumes/fcp/{fcp_id}**

Get the FCP usage in database for z/VM.

* Request:

.. restapi_parameters:: parameters.yaml

  - fcp_id: volume_fcp

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: fcp_usage

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_get_fcp_usage.tpl
   :language: javascript

Set FCP usage
-------------

**PUT /volumes/fcp/{fcp_id}**

Set the FCP usage in database for z/VM.

* Request:

.. restapi_parameters:: parameters.yaml

  - fcp_id: volume_fcp
  - userid: fcp_userid
  - reserved: fcp_reserved
  - connections: fcp_connections
  - fcp_template_id: fcp_template_id

* Response code:

  HTTP status code 200 on success.

* Response contents:

  No response.

Files
=====

Imports and exports raw file data.

These operations may be restricted to Feilong administrators.

Import file
-----------

**PUT /files**

Import binary file data to Feilong. Internal use only. Please set
the Content-Type of the request header to application/octet-stream. The body
contains the binary data.

* Request:

.. restapi_parameters:: parameters.yaml

  - Content-type: file_request_header

* Example call:

  curl http://192.168.99.3:8888/files -i -X PUT -H "X-Auth-Token: $token" -H
   "Content-Type: application/octet-stream" --data-binary @/root/testfile

* Response code:

  HTTP status code 200 on success.

* Response contents:

.. restapi_parameters:: parameters.yaml

  - output: file_import_output
  - dest_url: file_import_dest_url
  - filesize_in_bytes: imported_file_size
  - checksum: file_checksum

* Response sample:

.. literalinclude:: ../../zvmsdk/tests/fvt/api_templates/test_file_import_res.tpl
   :language: javascript


Export file
-----------

**POST /files**

Export file from Feilong, internal use only.

* Request:

.. restapi_parameters:: parameters.yaml

  - source_file: export_source_file

* Response code:

  HTTP status code 200 on success.

The response body contains the raw binary data that represents the actual file.
The Content-Type header contains the application/octet-stream value.
