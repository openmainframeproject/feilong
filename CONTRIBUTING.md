# Contributing to Feilong

We welcome contributions to Feilong! Bug reports, documentation and code are all useful.

- [Practical guide](#practical-guide): get the code, build it, test it, and open a pull request
- [Conventions](#conventions): what we expect from a change
- [A tour of the code](#a-tour-of-the-code): how Feilong works, for newcomers

Participants are bound to our [Code of Conduct](CODE_OF_CONDUCT.md). The roles in the project are described in [GOVERNANCE.md](GOVERNANCE.md), and the maintainers are listed in [MAINTAINERS.txt](MAINTAINERS.txt).


## Practical guide

### Report a bug or propose a change

Bugs and ideas go to the [Feilong issues](https://github.com/openmainframeproject/feilong/issues). Packaging problems go to the [Build Feilong issues](https://github.com/openmainframeproject/build-feilong/issues).

For a bug, please give enough information to reproduce it: the version of Feilong, the version of z/VM, the request that you sent, and the answer that you got.

If you are looking for something to work on, pick an issue and leave a comment there, so that nobody else starts the same work. Check also that no open pull request already covers it.

### Get the code

Fork the [repository](https://github.com/openmainframeproject/feilong) on GitHub, then:

```
git clone https://github.com/<your GitHub account>/feilong.git
cd feilong
git remote add upstream https://github.com/openmainframeproject/feilong.git
git fetch upstream
git checkout -b fix-something upstream/master
```

### Build

The Python code needs no build. Only the C programs of `zthin-parts` do. You need `gcc`, `make` and the development files of `libtirpc` (`libtirpc-devel` or `libtirpc-dev`, depending on the distribution):

```
cd zthin-parts
make
make clean
```

You do not need a mainframe for this step: the programs also compile on non-s390x architectures, which is enough to check your change.

### Run the checks and the unit tests

None of this needs a z/VM system. You need `tox`:

```
tox -e pep8      # code style
tox -e py311     # unit tests, with Python 3.11
```

GitHub runs these two checks on each pull request.

The unit tests only run in the environments listed in `tox.ini` (`py36`, `py37` and `py311`). Another one, such as `tox -e py313`, answers "OK" without running any test. With another version of Python, run the unit tests directly:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r test-requirements.txt
.venv/bin/python -m unittest discover -s smtLayer/tests/unit
.venv/bin/python -m unittest discover -s zvmsdk/tests/unit
```

To run the tests of one module only:

```
.venv/bin/python -m unittest zvmsdk.tests.unit.test_vmops
```

### Build the documentation

```
tox -e docs
```

The result is in `doc/build/html`. This command also generates `doc/source/errcode.csv` and `doc/source/zvmsdk.conf.sample` again, from the error codes and the options in the code. Commit these files only if your change is the reason why they differ.

### Run Feilong

To run Feilong, you need a Linux guest on z/VM. Follow the [Quick Start Guide](https://feilong.readthedocs.io/en/latest/quickstart.html). If you have no z/VM system, you can still contribute: say in the pull request what you could not test.

### Open a pull request

```
git commit -s
git push origin fix-something
```

Then open a pull request against the `master` branch on GitHub. Describe the problem, the solution, and how you tested it. Write `Fixes #<issue number>` in the description, so that the issue is closed when the pull request is merged.


## Conventions

- **Sign-off**: each commit must have a `Signed-off-by` line, which `git commit -s` adds. It means that you agree with the [Developer Certificate of Origin](https://developercertificate.org/). A check on the pull request verifies it.
- **Commit messages**: a short title that says what the commit does, then, if needed, an empty line and more details.
- **Size**: one subject per pull request. Small pull requests are easier to review.
- **Style**: `tox -e pep8` must pass. Lines have 120 characters at most.
- **Tests**: add or adapt the unit tests, for the failures as well as for the success.
- **Documentation**: a change that affects the documentation should update it in the same pull request. If the pull request is reverted, everything is reverted with it. For the REST API, look at:
  - `doc/source/restapi.rst` and `doc/source/parameters.yaml`;
  - the samples of requests and answers in `zvmsdk/tests/fvt/api_templates/`.
- **Compatibility**: other programs use the REST API. Say clearly in the pull request when you rename a parameter, or change the format of an answer.


## A tour of the code

### Feilong is a translator

On one side, modern tools speak HTTP and JSON. On the other side, z/VM speaks SMAPI (its system management API) and CP commands. Feilong runs in a Linux guest of the z/VM system, called the cloud connector, and translates between the two.

```
 Terraform, Go library, curl, ...
      |
      |  HTTP + JSON
      v
 [1]  zvmsdk/sdkwsgi      web service: routes, token, validation of the requests
      |
      |  local socket
      v
 [2]  zvmsdk              sdkserver: the logic, and the local databases
      |
      |  a line of text, for example "PowerVM LINUX01 on"
      v
 [3]  smtLayer            chooses the command to run
      |
      +--> smcli     -->  SMAPI     -->  z/VM
      +--> vmcp      -->  CP        -->  z/VM
      +--> iucvclnt  -->  iucvserv, inside the guest
```

There are two server processes: the web service [1], and `sdkserver` [2], which does the work. [2] and [3] are in the same process.

| Directory | Contents |
|---|---|
| `zvmsdk/` | the SDK: `api.py` is its entry point, then one module per subject (`vmops.py`, `networkops.py`, `volumeop.py`, ...) |
| `zvmsdk/sdkwsgi/` | the REST API: `handler.py` (routes), `handlers/` (code), `schemas/` (validation) |
| `smtLayer/` | the layer that runs the commands for z/VM |
| `zthin-parts/` | the C programs (`smcli`, `iucvclnt`, `iucvserv`) and the shell scripts that handle disks and images |
| `zvmconnector/` | the Python client library. The web service [1] also uses it to talk to `sdkserver` [2] |
| `doc/` | the documentation |

### The journey of a request

Let us start the guest `LINUX01`, with `POST /guests/LINUX01/action` and the body `{"action": "start"}`:

| File | What happens |
|---|---|
| `zvmsdk/sdkwsgi/handler.py` | `ROUTE_LIST` sends the request to `guest_action()` |
| `zvmsdk/sdkwsgi/handlers/guest.py` | `start()` validates the body, then sends `guest_start` to `sdkserver` |
| `zvmsdk/sdkserver.py` | calls the method of `SDKAPI` that has this name |
| `zvmsdk/api.py` | `guest_start()`: the decorator `@check_guest_exist()` first checks that Feilong knows the guest |
| `zvmsdk/vmops.py` | `guest_start()` asks for the start, then waits for the guest if the request has a timeout |
| `zvmsdk/smtclient.py` | `guest_start()` writes the line `PowerVM LINUX01 on` |
| `smtLayer/ReqHandle.py` | splits this line, and calls `powerVM.py` |
| `smtLayer/powerVM.py` | `activate()` runs `smcli Image_Activate -T LINUX01`, or a CP command if the option `use_smapi` is off |

Most requests follow the same path. The functions are short: open these files and follow the calls, it is the best way to discover the code.

### The requests to smtLayer

The lines such as `PowerVM LINUX01 on` look like shell commands, because `smtLayer` can also be used from the command line (`smtLayer/smtCmd.py`). But no shell is involved: `smtclient.py` gives the line to a Python function.

The first word is the function: `PowerVM`, `MakeVM`, `ChangeVM`, `DeleteVM`, `GetVM`, `GetHost`, `CmdVM`, `MigrateVM` or `SMAPI`. Each one has its own file in `smtLayer/`. At the top of the file, tables describe the operands.

You can display the help of a function, and see how a line is understood, without a z/VM system. Start `python3` at the root of the repository (in the virtual environment above, if you created it):

```python
from smtLayer.ReqHandle import ReqHandle

rh = ReqHandle()
rh.parseCmdline("PowerVM help")
print("\n".join(rh.driveFunction()["response"]))

rh = ReqHandle()
rh.parseCmdline("PowerVM LINUX01 off --maxwait 60")    # only reads the line
print(rh.function, rh.userid, rh.subfunction, rh.parms)
# POWERVM LINUX01 OFF {'maxWait': 60}
```

`driveFunction()` is what runs the request: without z/VM, use it only for the help.

The line is split like in a shell, so a value that contains blanks must be quoted.

### Good to know

- **Local databases**: Feilong keeps what it knows about the guests, the networks, the images and the FCP devices in separate SQLite databases (`zvmsdk/database.py`). z/VM has its own view, and the two can differ, for example when somebody changes a guest without Feilong.
- **Several steps, no transaction**: a request often changes the z/VM directory, the running guest and the databases, one after the other. When you add a step, think about what happens if it fails: undo what was done, or make sure that the same request can be sent again, and say in the error message what is left to do.
- **Inside the guests**: Feilong runs commands in the guests through IUCV, a communication channel of z/VM that needs no network. `iucvclnt` runs on the cloud connector, and `iucvserv` in each guest. When a guest starts, `zvmguestconfigure` receives the files that Feilong sent to its virtual reader, such as the configuration for `cloud-init`.
- **Errors**: the error codes and their messages are in `zvmsdk/returncode.py`, and the exceptions in `zvmsdk/exception.py`.
- **Unit tests**: they never talk to z/VM. `mock.patch` replaces the functions that do. When several `@mock.patch` lines are above a test, the lowest one gives the first argument of the test.
