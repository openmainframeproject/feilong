<!-- SPDX-License-Identifier: CC-BY-4.0 -->

![](https://github.com/openmainframeproject/artwork/raw/master/projects/feilong/feilong-color.svg)

![License](https://img.shields.io/github/license/OpenMainframeProject/feilong)

# Feilong

## Description
Feilong is a SDK for managing z/VM. It provides a set of APIs to operate z/VM including guest, image, network, volume etc.

## Used by
These products and projects rely on Feilong:

* [IBM Infrastructure Management for Z and LinuxONE](https://www.ibm.com/products/cloud-infrastructure-center) (IIM): IBM's infrastructure management product for IBM Z and LinuxONE.
   * [IBM Cloud Infrastructure Center](https://www.ibm.com/support/pages/ibm-cloud-infrastructure-center12x) (ICIC): the predecessor of IIM.
* [OpenStack](https://www.openstack.org):
   * the [z/VM driver of Nova](https://opendev.org/openstack/nova/src/branch/master/nova/virt/zvm)
   * the [z/VM plugin for Neutron](https://opendev.org/x/networking-zvm)
   * the [z/VM plugin for Ceilometer](https://opendev.org/x/ceilometer-zvm)
* [Feilong client library for Go](https://github.com/Bischoff/feilong-client-go): Feilong API for Go programs.
   * [Terraform provider for Feilong](https://registry.terraform.io/providers/Bischoff/feilong/latest): manages z/VM guests with Terraform.
* [zvm_ansible](https://github.com/IBM-Labs/zvm_ansible): manages z/VM with Ansible.
   * its [Ansible collection](https://github.com/IBM/zvm_ansible_collection)
* [zlma](https://github.com/openmainframeproject/zvm-community-tools/tree/main/zlma): z/VM and Linux administration from a browser.
* [z/VM OTel exporter](https://github.com/ca6iya/zvm-otel-exporter): exports z/VM host and guest metrics to Prometheus and OpenTelemetry.

Your product or project uses Feilong and is not listed? Please open an issue or a pull request!

## Quickstart
Please refer to [Quick Start Guide](https://feilong.readthedocs.io/en/latest/quickstart.html).

## Documentation
Please refer to [Documentation of Feilong](https://feilong.readthedocs.io/en/latest/).

## License
This package is licensed under the [Apache 2.0 License](LICENSE)

## Bug reporting
If you encounter any problem with this package, please open a bug in [Feilong issues](https://github.com/openmainframeproject/feilong/issues) (software bugs) or in [Build Feilong issues](https://github.com/openmainframeproject/build-feilong/issues) (packaging bugs).

## Governance
Feilong is a project hosted at the [Open Mainframe Project](https://openmainframeproject.com), and is openly governed as defined in [GOVERNANCE.md](GOVERNANCE.md).

----
<a rel="license" href="http://creativecommons.org/licenses/by/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by/4.0/80x15.png" /></a><br />Documentation license: <a rel="license" href="http://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0 International License</a>.
