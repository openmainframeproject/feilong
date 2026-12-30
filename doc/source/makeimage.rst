..
 Copyright Contributors to the Feilong Project.
 SPDX-License-Identifier: CC-BY-4.0

Image and cloud-init Configuration
**********************************

This section discusses setting up the Linux on System z(zLinux) that is the
target of the initial image capture, after capturing this zLinux, an image will
be generated, it can be used to import into Feilong's image
repository or Openstack glance for later deployment.

Image Requirements
==================

These are the requirements for an image to be captured and deployed by Feilong:

1. The supported Linux distributions are:

- RHEL 7.x
- RHEL 8.x
- RHEL 9.x
- RHEL 10.x
- SLES 12.x
- SLES 15.x
- SLES 16.x
- Ubuntu 20.04
- Ubuntu 22.04
- Ubuntu 24.04
- Ubuntu 26.04

where x is the zLinux's minor release number.

**NOTE**: FBA as root disk type is not supported for RHEL 8.1

2. The supported root disk type for capture/deploy are:

- FBA
- ECKD

**NOTE**: An image deployed via Feilong must match the disk type
configured by disk_pool in /etc/zvmsdk/zvmsdk.conf, only either FBA or ECKD image
can be deployed in zvmsdk, but not both at the same time. If you wish to switch
image types, you need to change the disk_pool configuration option and restart
sdkserver to make the changes take effect.

3. If you capture a zLinux with root disk size greater than 5GB, or if you deploy
   an image to an root disk larger than 5G in size, please modify the timeout value
   for httpd service to make it work expected. Please refer to :ref:`Configure Apache`
   section in this document for reference.

4. The zLinux that used as the source of the captured image should meet the
   following criteria:

  a. The root file system must not be on a logical volume

  b. The minidisk on which the root file system resides should be a minidisk of
     the same type as desired for a subsequent deploy (for example, an ECKD disk
     image should be captured for a subsequent deploy to an ECKD disk), and it should
     not be a full-pack minidisk, since cylinder 0 on full-pack minidisks is reserved.

  c. If the source image is captured from minidisk with virtual address 0100, it must
     be deployed to the virtual address 0100 of target Virtual Machine(VM) , otherwise, the deployed vm
     will failed to start up. The root disk's vdev can be configured with user_root_vdev
     option under zvm section in /etc/zvmsdk/zvmsdk.conf. The recommendation vdev of root
     disk is 0100, this is also the default value.

  d. The root disk should have a single partition. An ECKD root disk may
     also have a /boot/zipl partition before the root partition, as the SLES
     images built with KIWI do: the root file system must then be on the last
     partition, which Feilong extends when the image is deployed to a larger
     disk. On an FBA root disk, Feilong only extends a single partition

  e. Feilong only support deploy an image to a disk larger or equal than
     the source image's root disk size , otherwise, it would result in loss of data.
     The image's root disk size can be got by command.

    .. code-block:: text

        hexdump -C -n 64 <image_path>

Make a Deployable Image for Feilong
===================================

Install Linux on z Systems(zLinux) in a Virtual Machine
-------------------------------------------------------

1. Prepare a Linux on z Systems virtual server in the z/VM system. You will
   have to make adjustments to the procedures that are documented in the below cook
   book in order to keep the resulting virtual server within the bounds of the above
   image requirements.

- For RHEL 8.2 installation, see http://www.redbooks.ibm.com/abstracts/sg248303.html
- For SLES 12 installation, see http://www.redbooks.ibm.com/abstracts/sg248890.html
- For Ubuntu installation, see http://www.redbooks.ibm.com/abstracts/sg248354.html

2. Install the mkisofs and openssl modules on it, as well as the s390 tools
   used by zvmguestconfigure and Feilong (``vmur``, ``chccwdev``, ``chzdev``):
   the s390utils-base and s390utils-core packages on RHEL, the s390-tools
   package on SLES and Ubuntu. Minimal installations of RHEL 10 and its
   rebuilds do not include s390utils-base.

3. Make sure SELinux is disabled and the SSH connection (default port number is 22)
   can pass the firewall.

4. Set UseDNS no in /etc/ssh/sshd_config file in order to improve the inventory
   collection efficiency.

5. For Ubuntu, you must enable root ssh access. By default, root ssh access
   is not enabled.

Installation and Configuration of IUCV service in zLinux
--------------------------------------------------------

Feilong manages the deployed VM via IUCV channel. IUCV service
should be configured on zLinux before capture it to make image. Following the below
steps to install and configure IUCV service.

1. Logon your BYOL (Bring Your Own Linux, which will be used to represent the Linux
   on which the Feilong will be run), and copy the following files
   to target VM

   .. code-block:: text

       scp -r /opt/zthin/bin/IUCV/ root@<zLinux_ip>:/root/

   Where: <zLinux_ip> is the ip address of zLinux

2. Logon zLinux, install and configure IUCV service by commands:

   .. code-block:: text

       cd /root/IUCV
       bash iucvserverdaemoninstaller.sh -a <auth_userid>

   Where: auth_userid is the userid of the BYOL that can talk to zLinux via
   IUCV channel, case insensitive, for example:

   .. code-block:: text

       bash iucvserverdaemoninstaller.sh -a OPNCLOUD
       Setting the authorized client userid to be: OPNCLOUD
       IUCV server daemon is configured and started successfully

   You may get the detailed usage of iucvserverdaemoninstaller.sh by command:

   .. code-block:: text

       bash iucvserverdaemoninstaller.sh -h

3. Logon your BYOL, run a simple command to check if the iucv
   channel is set up correctly by command:

   .. code-block:: text

       /opt/zthin/bin/IUCV/iucvclnt <zLinux_userid> date

   Where: <zLinux_userid> is the userid of zLinux.

If above commands execute successfully, you may continue to next steps.
Otherwise, stop here and re-check the configuration.

**NOTE**: /opt/zthin/bin/IUCV/iucvserv is dynamically linked: it needs a C
library at least as recent as the one of the system where it was built. Check
the versions it requires on the BYOL, and the version of the zLinux:

.. code-block:: text

    objdump -T /opt/zthin/bin/IUCV/iucvserv | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
    ldd --version | head -1

If the zLinux has an older C library, with a BYOL whose iucvserv requires
glibc 2.34, the IUCV server daemon does not start, the command of step 3
fails with "ERROR connecting socket: Connection refused". This happens
for example wth RHEL 8 (glibc 2.28), SLES 12 (glibc 2.22),
or Ubuntu 20.04 (glibc 2.31).

As a workaround, build a statically linked iucvserv on the BYOL,
and copy it over the iucvserv of the IUCV directory before step 2.
Use it only in that case: a static iucvserv is larger
(about 780 KB instead of 22 KB), and it does not get the security fixes
of the C library of the zLinux.

The build needs gcc and the static C library
(glibc-devel-static on SLES, glibc-static on RHEL, libc6-dev on Ubuntu):

.. code-block:: text

    gcc -static -s -I <feilong_source>/zthin-parts/zthin/include/IUCV \
        -o iucvserv <feilong_source>/zthin-parts/zthin/src/IUCV/iucvserver.c

Where: <feilong_source> is a copy of the Feilong source.


Configuration of cloud-init in zLinux
-------------------------------------
To do useful work with the user data, the zLinux image must be configured to
run a service that retrieves the user data passed from the Feilong
and then takes some actions based on the contents of that data. This task can
be done by cloud-init.

For zLinux images that deployed by Feilong, zvmguestconfigure must
be installed and started before cloud-init.
These steps of configuration zvmguestconfigure and cloud-init are described in subsequent sections.

Configuration of zvmguestconfigure in zLinux
--------------------------------------------
The zvmguestconfigure script/service must be installed in the zLinux so it
can process the request files transmitted by Feilong to the
reader of the zLinux as a class X file. zvmguestconfigure also act as the bridge
between the zLinux and higher layer of zVM Cloud. Take spawning a VM via Openstack
nova-zvm-driver for example, the image uses cloud-init.
If customer spawn a new VM with some customized data to initialize
the VM via nova boot command. The overall work flow of the customized data is
listed as below:

1. Openstack nova-zvm-driver generate the cfgdrive.iso file which is iso9660 format
   and with label 'config-2', this file is used to customize the target VM

2. nova-zvm-driver then call Feilong to punch the cfgdrive.iso file to
   target VM's reader

3. When target VM start up, the installed zvmguestconfigure will download cfgdrive.iso
   file and then mount it as loop device

4. When cloud-init run, it will automatically find the proper configure drive data source
   via command ``blkid -t TYPE=iso9660 -o device``, then consume the data provided
   by cfgdrive.iso to customize the VM

The Feilong supports initiating changes to zLinux while it is shut
down or the virtual machine is logged off. The changes to zLinux are implemented
using zvmguestconfigure that is run when Linux is booted the next time. The steps
of how to install zvmguestconfigure is described in subsequent sections.

Configuration of zvmguestconfigure on RHEL and SLES
...................................................

Perform the following steps:

1. Log on your BYOL, and copy the zvmguestconfigure script and the zvmguestconfigure.service
   file to your zLinux. They are located in the /var/lib/zvmsdk/ folder of the
   Feilong server if it was installed from packages, and in the tools/share/ folder
   of the Feilong sources.

2. Logon on your zLinux, change the script to specify the authorizedSenders in
   zvmguestconfigure file. It is recommended that this be set to a list of user IDs
   which are allowed to transmit changes to the machine. At a minimum, this list
   should include the userid of BYOL, which is usually OPNCLOUD. (It can be set
   to '*', which indicates any virtual machine on the same LPAR may send configuration requests to it).

3. Copy the zvmguestconfigure script to the /usr/bin/ folder and make it executable.

4. Install the zvmguestconfigure.service in the target zLinux:

- If the target Linux machine is RHEL, copy the zvmguestconfigure.service file to: /lib/systemd/system

- If the target Linux machine is SLES, copy the zvmguestconfigure.service file to: /usr/lib/systemd/system.
  On SLES 12 and SLES 15, which use wicked, it is recommended that you change NetworkManager.service
  to wicked.service in zvmguestconfigure.service. SLES 16 uses NetworkManager: keep the file as it is.

5. Enable the zvmguestconfigure service by issuing:

   .. code-block:: text

       systemctl enable zvmguestconfigure.service

6. Start the zvmguestconfigure service by issuing:

   .. code-block:: text

       systemctl start zvmguestconfigure.service

Configuration of zvmguestconfigure on Ubuntu
............................................

1. Logon your BYOL, and copy the zvmguestconfigure script and the zvmguestconfigure.service
   file to your zLinux. They are located in the /var/lib/zvmsdk/ folder of the
   Feilong server if it was installed from packages, and in the tools/share/ folder
   of the Feilong sources.

2. Logon your zLinux, change the script to specify the authorizedSenders in
   zvmguestconfigure file. It is recommended that this be set to a list of user IDs
   which are allowed to transmit changes to the machine. At a minimum, this list
   should include the userid of BYOL. (It can be set to '*', which indicates any
   virtual machine on the same LPAR may send configuration requests to it)

3. On zLinux, copy the zvmguestconfigure script to the /usr/bin/ folder and make
   it executable.

4. Install the zvmguestconfigure.service in the target Ubuntu machine, tailor the
   zvmguestconfigure.service file for an Ubuntu image by modifying the file
   contents as follows:

   .. code-block:: text

       [Unit]
       Description=Activation engine for configuring z/VM when it starts
       Wants=local-fs.target
       After=local-fs.target
       Before=cloud-init-local.service network-pre.target
       [Service]
       Type=oneshot
       ExecStart=/usr/bin/zvmguestconfigure start
       StandardOutput=journal+console
       [Install]
       WantedBy=multi-user.target

   After that, copy the zvmguestconfigure.service file to /lib/systemd/system. If the
   target Linux machine is Ubuntu 20.04, copy the zvmguestconfigure.service.ubuntu file
   to: /lib/systemd/system, and rename to zvmguestconfigure.service.

5. Enable the zvmguestconfigure service by issuing:

   .. code-block:: text

       systemctl enable zvmguestconfigure.service

6. Start the zvmguestconfigure service by issuing:

   .. code-block:: text

       systemctl start zvmguestconfigure.service

Installation and Configuration of cloud-init
--------------------------------------------

Please note that if customer won't pass customize data via openstack configdrive,
cloud-init will not need to be installed. In this case, the steps in this section
can be ignored.

OpenStack uses cloud-init as its activation engine.Some distributions include
cloud-init either already installed or available to be installed.
If your distribution does not include cloud-init, you can download the code
from https://launchpad.net/cloud-init/+download. After
installation, if you issue the following shell command and no errors occur,
cloud-init is installed correctly.

.. code-block:: text

    cloud-init init --local

Installation and configuration of cloud-init differs among different Linux
distributions, and cloud-init source code may change. This section provides
general information, but you may have to tailor cloud-init to meet the needs
of your Linux distribution. You can find a community-maintained list of
dependencies at http://ibm.biz/cloudinitLoZ.

The z/VM OpenStack support has been tested with:
- cloud-init 0.7.6 for RHEL 7.x and SLES 12.x
- cloud-init 18.4 for SLES 15
- cloud-init 18.5 for RHEL 8.1
- cloud-init 20.1 for Ubuntu 20.04.

If you are using a different version of cloud-init, you should change your
specification of the indicated commands accordingly. During cloud-init
installation, some dependency packages may be required. You can use yum/zypper
and python setuptools to easily resolve these dependencies.
See https://pypi.python.org/pypi/setuptools for more information.

Installation and Configuration of cloud-init on RHEL 7 and SLES 12
..................................................................

1. Download cloud-init (for example 0.7.6) from https://launchpad.net/cloud-init/+download.

2. Untar it with this command:

   .. code-block:: text

       tar -zxvf cloud-init-0.7.6.tar.gz

3. Issue the following commands to install cloud-init:

   .. code-block:: text

        cd ./cloud-init-0.7.6
        python setup.py build
        python setup.py install --init-system systemd

4. OpenStack on z/VM uses ConfigDrive as the data source during the installation
   process. You must add the following lines to the default
   configuration file, /etc/cloud/cloud.cfg:

   .. code-block:: text

       # Example datasource config
       # datasource:
       #   Ec2:
       #
       # metadata_urls: [ ’blah.com’ ]
       #
       # timeout: 5 # (defaults to 50 seconds)
       #
       #     max_wait: 10 # (defaults to 120 seconds)
       datasource_list: [ ConfigDrive, None ]
       datasource:
         ConfigDrive:
           dsmode: local

   **NOTE:** please pay attention to the indentation, otherwise, cloud-init may not
   work as expected.

5. In order to work well with other products, the service start up sequence
   for cloud-init-local and cloud-init should be changed to the following.
   (The cloud-init related service files are located in the folder
   /lib/systemd/system/ for RHEL7.x and in /usr/lib/systemd/system/ for SLES12.x)

   .. code-block:: text

     cat /lib/systemd/system/cloud-init-local.service
     [Unit]
     Description=Initial cloud-init job (pre-networking)
     Wants=local-fs.target sshd.service sshd-keygen.service
     After=local-fs.target sshd.service sshd-keygen.service
     [Service]
     Type=oneshot
     ExecStart=/usr/bin/cloud-init init --local
     RemainAfterExit=yes
     TimeoutSec=0
     # Output needs to appear in instance console output
     StandardOutput=journal+console
     [Install]
     WantedBy=multi-user.target

     # cat /lib/systemd/system/cloud-init.service
     [Unit]
     Description=Initial cloud-init job (metadata service crawler)
     After=local-fs.target network.target cloud-init-local.service
     Requires=network.target
     Wants=local-fs.target cloud-init-local.service
     [Service]
     Type=oneshot
     ExecStart=/usr/bin/cloud-init init
     RemainAfterExit=yes
     TimeoutSec=0
     # Output needs to appear in instance console output
     StandardOutput=journal+console
     [Install]
     WantedBy=multi-user.target

6. Manually create the cloud-init-tmpfiles.conf file:

   .. code-block:: text

        touch /etc/tmpfiles.d/cloud-init-tmpfiles.conf

   Insert comments into the file by issuing the following command:

   .. code-block:: text

       echo "d /run/cloud-init 0700 root root - -" > /etc/tmpfiles.d/cloud-init-tmpfiles.conf

7. Because RHEL does not have a syslog user by default, you have to add it manually:

   .. code-block:: text

        useradd syslog

8. In /etc/cloud/cloud.cfg, remove the ubuntu-init-switch, growpart and
   resizefs modules from the cloud_init_modules section. Here is the
   cloud_init_modules section after the change:

   .. code-block:: text

         # The modules that run in the ’init’ stage
         cloud_init_modules:
          - migrator
          - seed_random
          - bootcmd
          - write-files
          - set_hostname
          - update_hostname
          - update_etc_hosts
          - ca-certs
          - rsyslog
          - users-groups
          - ssh

9. In /etc/cloud/cloud.cfg, remove the emit_upstart, ssh-import-id,
   grub-dpkg, apt-pipelining, apt-config, landscape, and byobu modues
   from the cloud_config section. Here is the cloud_config_modules section
   after the change:

   .. code-block:: text

     cloud_config_modules:
     # Emit the cloud config ready event
     # this can be used by upstart jobs for ’start on cloud-config’.
      - disk_setup
      - mounts
      - locale
      - set-passwords
      - package-update-upgrade-install
      - timezone
      - puppet
      - salt-minion
      - mcollective
      - disable-ec2-metadata
      - runcmd

10. The default /etc/cloud/cloud.cfg file is for ubuntu,
    and must be updated for RHEL and SLES. To tailor this file for RHEL and SLES:

  a. Change the disable_root: true line to: disable_root: false

  b. In the system_info section, replace distro:ubuntu with distro:rhel or distro:sles according to
     the distribution you will use.

  c. Change the default user name, password, and gecos under default_user configuration section as needed for your installation.

  d. Change the groups tag to remove the user groups that are not available on this distribution. When cloud-init starts up at first time, it will create the specified users and groups. The following is a sample configuration for SLES:

  .. code-block:: text

      system_info:
      # This will affect which distro class gets used
      distro: sles
       # Default user name + that default user’s groups (if added/used)
      default_user:
       name: sles
       lock_passwd: false
       plain_text_passwd: ’sles’
       gecos: sles15user
       groups: users
       sudo: ["ALL=(ALL) NOPASSWD:ALL"]
       shell: /bin/bash

  For more information on cloud-init configurations, see: http://cloudinit.readthedocs.org/en/latest/topics/examples.html

11. Enable and start the cloud-init related services by issuing the following commands:

    .. code-block:: text

        systemctl enable cloud-init-local.service
        systemctl start cloud-init-local.service
        systemctl enable cloud-init.service
        systemctl start cloud-init.service
        systemctl enable cloud-config.service
        systemctl start cloud-config.service
        systemctl enable cloud-final.service
        systemctl start cloud-final.service

   If you experience problems the first time you start cloud-config.service and
   cloud-final.service, try starting them again.

12. Ensure all cloud-init services are in active status by issuing the following commands:

    .. code-block:: text

        systemctl status cloud-init-local.service
        systemctl status cloud-init.service
        systemctl status cloud-config.service
        systemctl status cloud-final.service

13. Optionally, you can start the multipath service:

    .. code-block:: text

        systemctl enable multipathd
        systemctl start multipathd
        systemctl status multipathd

14. Remove the /var/lib/cloud directory (if it exists), so that cloud-init will
    not run after a reboot:

    .. code-block:: text

        rm -rf /var/lib/cloud

Installation and Configuration of cloud-init on RHEL 8 and later, SLES 15, and SLES 16
......................................................................................

Enable the system repositories of RHEL 8 and later, SLES 15, and SLES 16 to ensure that they can install software via dnf and zypper.

1. Install cloud-init by the command:

  a. For RHEL:

     .. code-block:: text

        dnf install cloud-init

  b. For SLES:

     .. code-block:: text

        zypper install cloud-init

2. OpenStack on z/VM uses ConfigDrive as the data source during the
   installation process. You must add the following lines to the
   default configuration file, /etc/cloud/cloud.cfg. Remember to disable network
   configuration because network configuration is done by zvmguestconfigure.

   .. code-block:: text

       # Example datasource config
       # datasource:
       #   Ec2:
       #
       # metadata_urls: [ ’blah.com’ ]
       #
       # timeout: 5 # (defaults to 50 seconds)
       #
       #     max_wait: 10 # (defaults to 120 seconds)
       datasource_list: [ ConfigDrive, None ]
       datasource:
         ConfigDrive:
           dsmode: local
       network: {config: disabled}

   **NOTE:** please pay attention to the indentation, otherwise, cloud-init may not
   work as expected.

3. Optionally, enable root login by configuring the /etc/cloud/cloud.cfg file:

   .. code-block:: text

       disable_root: false

4. Enable and start the cloud-init related services by issuing the following commands:

   .. code-block:: text

       systemctl enable cloud-init-local.service
       systemctl start cloud-init-local.service
       systemctl enable cloud-init.service
       systemctl start cloud-init.service
       systemctl enable cloud-config.service
       systemctl start cloud-config.service
       systemctl enable cloud-final.service
       systemctl start cloud-final.service

   If you experience problems the first time you start cloud-config.service and
   cloud-final.service, try starting them again.

5. Ensure all cloud-init services are in active status by issuing the following commands:

   .. code-block:: text

       systemctl status cloud-init-local.service
       systemctl status cloud-init.service
       systemctl status cloud-config.service
       systemctl status cloud-final.service

6. Remove the /var/lib/cloud directory (if it exists), so that cloud-init will
    not run after a reboot:

   .. code-block:: text

       rm -rf /var/lib/cloud

Installation and Configuration of cloud-init on Ubuntu
......................................................

For Ubuntu, cloud-init is installed by default. However, the Ubuntu server
installer disables it for the installed system: it writes
/etc/cloud/cloud.cfg.d/99-installer.cfg, which forces the ``None`` data
source, and it creates /etc/cloud/cloud-init.disabled at first boot.
Remove both, otherwise the configuration drive of Feilong is ignored:

.. code-block:: text

    rm -f /etc/cloud/cloud.cfg.d/99-installer.cfg /etc/cloud/cloud-init.disabled

1. OpenStack on z/VM uses ConfigDrive as the data source during the
   installation process. You must add the following lines to a file of
   /etc/cloud/cloud.cfg.d/ that is read after the others, for example
   /etc/cloud/cloud.cfg.d/99-feilong.cfg (a ``datasource_list`` in
   /etc/cloud/cloud.cfg would be overridden by the files of that directory):

   .. code-block:: text

       # Example datasource config
       # datasource:
       #   Ec2:
       #
       # metadata_urls: [ ’blah.com’ ]
       #
       # timeout: 5 # (defaults to 50 seconds)
       #
       #     max_wait: 10 # (defaults to 120 seconds)
       datasource_list: [ ConfigDrive, None ]
       datasource:
         ConfigDrive:
           dsmode: local

   **NOTE:** please pay attention to the indentation, otherwise, cloud-init may not
   work as expected.

2. Enable root login by configuring the /etc/cloud/cloud.cfg file:

   .. code-block:: text

       disable_root: false

3. Optionally, you can tailor the modules that run during the cloud-config
   stage or the cloud-final stage by modifying cloud_config_modules or
   cloud_final_modules in /etc/cloud/cloud.cfg file.
   Enable and start the cloud-init related services by issuing the following commands:

   .. code-block:: text

      ln -s /usr/local/bin/cloud-init /usr/bin/cloud-init
      systemctl enable cloud-init-local.service
      systemctl start cloud-init-local.service
      systemctl enable cloud-init.service
      systemctl start cloud-init.service
      systemctl enable cloud-config.service
      systemctl start cloud-config.service
      systemctl enable cloud-final.service
      systemctl start cloud-final.service

4. Ensure all cloud-init services are in active status by issuing the following commands:

   .. code-block:: text

      systemctl status cloud-init-local.service
      systemctl status cloud-init.service
      systemctl status cloud-config.service
      systemctl status cloud-final.service

5. If you intend to use persistent disks, start the multipath service:

   .. code-block:: text

      systemctl enable multipathd
      systemctl start multipathd
      systemctl status multipathd

6. Remove the /var/lib/cloud directory (if it exists), so that cloud-init will
   not run after a reboot:

   .. code-block:: text

       rm -rf /var/lib/cloud

Preparation of the zLinux for Capture
-------------------------------------

Before you shut down the zLinux for capture, empty its machine ID, so that
each deployed VM generates its own machine ID when it boots for the first time:

.. code-block:: text

    truncate -s 0 /etc/machine-id

Do not remove /etc/machine-id: if the file is missing, the deployed VM may
not boot. On AlmaLinux 9, for example, systemd stops with "System cannot
boot: Missing /etc/machine-id and /etc is mounted read-only".

On the distributions that use NetworkManager (RHEL 9 and later, SLES 16),
also remove the connection profiles whose name is not
``enc<vdev>.nmconnection``, for example ``Wired connection 1``, from
/etc/NetworkManager/system-connections/: Feilong only replaces the
profiles it names this way, and a remaining profile would compete with
them for the same device.

cloud-init has run on the zLinux: it may have written SSH settings that would
apply to every deployed VM, for example /etc/ssh/sshd_config.d/50-cloud-init.conf
with ``PasswordAuthentication no`` on Ubuntu. Remove them, unless you want them
in the image:

.. code-block:: text

    rm -f /etc/ssh/sshd_config.d/50-cloud-init.conf

Also remove the files that the installer leaves behind: they can hold
passwords or keys. Step 7 of `Alternative: Preparation of the zLinux Offline`_
lists them.

Alternative: Preparation of the zLinux Offline
----------------------------------------------

The steps above are done on the running zLinux. You can also do them from
the BYOL, on the root disk of the zLinux while its userid is logged off. The
zLinux then does not boot between its installation and its capture, so it
generates no SSH host keys and no cloud-init state that would have to be
removed, and the IUCV channel does not need to work before the capture. The installation can then be fully automated (kickstart, AutoYaST,
Ubuntu autoinstall); it must include the packages listed in
`Install Linux on z Systems(zLinux) in a Virtual Machine`_, and cloud-init.

The commands below run as root on the BYOL. They assume that the root file
system of the zLinux is on the first partition of its 0100 disk, that 0200
is a free virtual address on the BYOL, that the userid of the BYOL is
OPNCLOUD, and that <feilong_source> is a copy of the Feilong source.

1. Shut down the zLinux and log off its userid. Link its root disk on the
   BYOL and mount it. The BYOL must be allowed to link the disk in write mode,
   for example with ``OPTION LNKNOPAS`` in its directory entry:

   .. code-block:: text

       vmcp link <zLinux_userid> 0100 0200 MR
       chccwdev -e 0.0.0200
       lsdasd 0.0.0200
       mount /dev/<dasdX>1 /mnt
       for d in dev proc sys; do mount --bind /$d /mnt/$d; done

   Where: <dasdX> is the device name that lsdasd shows, for example dasdb.

2. Install the IUCV server. These are the steps of
   iucvserverdaemoninstaller.sh, without starting the service:

   .. code-block:: text

       cp /opt/zthin/bin/IUCV/iucvserv /mnt/usr/bin/iucvserv
       cp /opt/zthin/bin/IUCV/iucvserd.service /mnt/usr/lib/systemd/system/
       echo -n OPNCLOUD > /mnt/etc/iucv_authorized_userid

   For a zLinux with an older C library than the BYOL, copy the statically linked
   iucvserv instead, see `Installation and Configuration of IUCV service in zLinux`_.

3. Install zvmguestconfigure, with the service file tailored for the
   distribution as described in
   `Configuration of zvmguestconfigure in zLinux`_:

   .. code-block:: text

       sed "s/^authorizedSenders=.*/authorizedSenders='OPNCLOUD'/" \
           <feilong_source>/tools/share/zvmguestconfigure > /mnt/usr/bin/zvmguestconfigure
       chmod 755 /mnt/usr/bin/zvmguestconfigure
       cp <tailored_service_file> /mnt/usr/lib/systemd/system/zvmguestconfigure.service

4. Configure cloud-init as described in
   `Installation and Configuration of cloud-init`_, in a file of
   /etc/cloud/cloud.cfg.d/. On Ubuntu, the second command removes the files
   with which the installer disables cloud-init; on the other distributions,
   it does nothing:

   .. code-block:: text

       cat > /mnt/etc/cloud/cloud.cfg.d/99-feilong.cfg << EOF
       datasource_list: [ ConfigDrive, None ]
       datasource:
         ConfigDrive:
           dsmode: local
       network: {config: disabled}
       disable_root: false
       EOF
       rm -f /mnt/etc/cloud/cloud.cfg.d/99-installer.cfg /mnt/etc/cloud/cloud-init.disabled

5. Enable the services. They cannot be started offline: they start at the
   first boot of each deployed VM:

   .. code-block:: text

       chroot /mnt systemctl enable iucvserd.service zvmguestconfigure.service \
           cloud-init-local.service cloud-init.service cloud-config.service cloud-final.service

6. If the zLinux uses SELinux (RHEL, SLES 16), disable it, as required in
   `Install Linux on z Systems(zLinux) in a Virtual Machine`_:

   .. code-block:: text

       sed -i 's/^SELINUX=.*/SELINUX=disabled/' /mnt/etc/selinux/config

7. Remove the per-instance data, as in `Preparation of the zLinux for Capture`_,
   and the files that the installer leaves behind: they can hold passwords or
   keys. On Ubuntu, /etc/netplan/00-installer-config.yaml is the network
   configuration of the installation, which would compete with the one that
   Feilong writes:

   .. code-block:: text

       rm -rf /mnt/var/lib/cloud /mnt/etc/ssh/ssh_host_*
       truncate -s 0 /mnt/etc/machine-id
       # RHEL
       rm -rf /mnt/root/anaconda-ks.cfg /mnt/root/original-ks.cfg /mnt/var/log/anaconda
       # SLES
       rm -rf /mnt/root/autoinst.xml /mnt/var/adm/autoinstall/cache /mnt/var/adm/autoinstall/logs
       # Ubuntu
       rm -rf /mnt/var/log/installer /mnt/etc/netplan/00-installer-config.yaml

   Also remove any SSH key that you used during the installation, and on
   RHEL 9 and later and SLES 16, the NetworkManager connection profiles
   described in `Preparation of the zLinux for Capture`_.

8. Unmount and detach the disk:

   .. code-block:: text

       umount -R /mnt
       chccwdev -d 0.0.0200
       vmcp detach 0200

Then capture the zLinux as described in
`Capture the zLinux to Generate the Image`_. As the image was never started,
deploy it once before you use it, and check that its services started
(``systemctl --failed``) and that the IUCV channel works
(``/opt/zthin/bin/IUCV/iucvclnt <userid> date``).

Starting from a SLES Disk Image Built with KIWI
...............................................

For SLES 15 SP7 and SLES 16, SUSE provides ready-made disk images for ECKD
disks, built with KIWI, for example
SLES-16.1-Minimal-Image.s390x-dasd-Cloud-GM2.raw.xz. The "Cloud" variant
includes cloud-init. Instead of installing the zLinux, you can write such an
image to its root disk and prepare it offline. The image has two partitions:
/boot/zipl, then the root file system.

Use a userid with a 0100 ECKD minidisk at least as large as the image, that
stays logged off: it is never started. Replace step 1 above by:

1. Link the disk, format it, and write the image to it:

   .. code-block:: text

       vmcp link <zLinux_userid> 0100 0200 MR
       chccwdev -e 0.0.0200
       lsdasd 0.0.0200
       dasdfmt -y -b 4096 -d cdl /dev/<dasdX>
       xz -dc <image>.raw.xz | dd of=/dev/<dasdX> bs=1M iflag=fullblock oflag=direct
       partprobe /dev/<dasdX>

2. The volume table of contents (VTOC) of the image describes a disk of the
   size of the image. With SLES 15 SP7, the root partition is then not
   extended at first boot. Write the VTOC again for this disk, with the same
   partitions: display them, and note the start and end tracks of the two
   partitions:

   .. code-block:: text

       fdasd -p /dev/<dasdX>
       printf '[<start1>,<end1>]\n[<start2>,<end2>]\n' > vtoc.conf
       fdasd -s -c vtoc.conf /dev/<dasdX>
       partprobe /dev/<dasdX>

3. Mount the root partition, the second one:

   .. code-block:: text

       mount /dev/<dasdX>2 /mnt
       for d in dev proc sys; do mount --bind /$d /mnt/$d; done

Then continue with step 2 above. In step 3, use the zvmguestconfigure.service
file for wicked on SLES 15 and the original one on SLES 16. In step 7, also
remove the first boot wizard: otherwise the deployed VM displays it on its
console and waits for an answer:

.. code-block:: text

    rm -f /mnt/var/lib/YaST2/reconfig_system

Capture the zLinux to Generate the Image
========================================

After zLinux is well configured for capture, shut down it and logoff the userid,
then perform the following steps to generate the image:

Logon your BYOL, type the command:

.. code-block:: text

    /opt/zthin/bin/creatediskimage <zLinux_userid> <vdev> <image_location>

Where:
<zLinux_userid> is the userid of the zLinux,
<vdev> is the device number for capture,
<image_location> is the image's store location


Import the Images to Feilong
============================

If you want to import the image to Feilong, you can use REST API.
Type the following command:

.. code-block:: text

    # curl http://1.2.3.4:8080/images -H "Content-Type:application/json" -H 'X-Auth-Token:<your token>' -X POST -d '{"image": {"url": "file:///var/lib/zvmsdk/images/0100", "image_meta": {"os_version": "rhel8.1"}, "image_name": "0100", "remote_host": "root@6.7.8.9"}}'
    {"rs": 0, "overallRC": 0, "modID": null, "rc": 0, "output": "", "errmsg": ""}

Please note that if the source image is located at same server as BYOL, there is no need
to specify the remote_host parameter in data field. And please refer to :ref:`TokenUsage` to get
your token to fill in the request area ``<your token>``.

Verify the import result by command:

.. code-block:: text

    # curl http://127.0.0.1:8080/images?imagename=0100 -X GET -H "Content-Type:application/json" -H 'X-Auth-Token:<your token>'
    {"rs": 0, "overallRC": 0, "modID": null, "rc": 0, "output": [{"image_size_in_bytes": "236435482", "disk_size_units": "1100:CYL", "checksum": "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e", "comments": null, "imagename": "0100", "imageosdistro": "rhel8.1", "type": "rootonly"}], "errmsg": ""}

During image import you may meet following error:

.. code-block:: text

    {u'rs': 10, u'overallRC': 300, u'modID': 40, u'rc': 300, u'output': u'', 'errmsg': u"Image import error:
    Copying image file from remote filesystem failed with error Warning: Permanently added '6.7.8.9' (ECDSA)
    to the list of known hosts.\r\nPermission denied, please try again.\r\nPermission denied, please try again.
    \r\nPermission denied (publickey,gssapi-keyex,gssapi-with-mic,password).\r\n"}

If similar error happens, you need to configure the ssh authentication between
your BYOL server and the server that source image located. You need to append the
public key of the owner that running sdkserver to the .ssh/authorized_keys file of
the user where your source image located. Please refer to :ref:`ssh_key` for reference.

