# Contributing to Feilong

We welcome contributions to Feilong! Bug reports, documentation and code are all useful.

- [Practical guide](#practical-guide): get the code, build it, test it, and open a pull request
- [Conventions](#conventions): what we expect from a change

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
