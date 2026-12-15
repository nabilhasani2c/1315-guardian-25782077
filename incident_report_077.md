# Incident Report - Guardian 077

Project: Autonomous Network Guardian
NPM: 25782077
Monitoring interval: 15 seconds


## Incident #1 - detected 2026-12-15 08:51:43

| Device | Code | Item | Expected | Actual |
|---|---|---|---|---|
| S1 | GS-02 | syslog | 192.168.77.1 | missing |


### Remediation attempt 1

Command: `ansible-playbook -i inventory.yaml deploy_golden.yaml --limit S1`

Exit code: 0

PLAY RECAP:

```text
 *********************************************************************
S1                         : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   


```

Error:

```text
[WARNING]: Collection cisco.ios does not support Ansible version 2.13.13
[WARNING]: Collection ansible.netcommon does not support Ansible version
2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: ansible-pylibssh not installed, falling back to paramiko
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13

```

### Verified recovered (2026-12-15 08:52:08)

Time to recover: 25 seconds after 1 attempt(s).


## Incident #1 - detected 2026-12-15 08:58:49

| Device | Code | Item | Expected | Actual |
|---|---|---|---|---|
| R1 | GS-02 | syslog | 192.168.77.1 | missing |
| R1 | GS-03 | Loopback77 | 10.77.77.1/32 | PROTECTED_BY_GUARDIAN_077 | up | IP=OK, description=wrong, interface=down |


### Remediation attempt 1

Command: `ansible-playbook -i inventory.yaml deploy_golden.yaml --limit R1`

Exit code: 0

PLAY RECAP:

```text
 *********************************************************************
R1                         : ok=4    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   


```

Error:

```text
[WARNING]: Collection cisco.ios does not support Ansible version 2.13.13
[WARNING]: Collection ansible.netcommon does not support Ansible version
2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: ansible-pylibssh not installed, falling back to paramiko
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13

```

### Remediation attempt 2

Command: `ansible-playbook -i inventory.yaml deploy_golden.yaml --limit S2`

Exit code: 0

PLAY RECAP:

```text
 *********************************************************************
S2                         : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   


```

Error:

```text
[WARNING]: Collection cisco.ios does not support Ansible version 2.13.13
[WARNING]: Collection ansible.netcommon does not support Ansible version
2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: ansible-pylibssh not installed, falling back to paramiko
[WARNING]: To ensure idempotency and correct diff the input configuration lines
should be similar to how they appear if present in the running configuration on
device
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13

```

### Remediation attempt 3

Command: `ansible-playbook -i inventory.yaml deploy_golden.yaml --limit S5`

Exit code: 0

PLAY RECAP:

```text
 *********************************************************************
S5                         : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   


```

Error:

```text
[WARNING]: Collection cisco.ios does not support Ansible version 2.13.13
[WARNING]: Collection ansible.netcommon does not support Ansible version
2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: ansible-pylibssh not installed, falling back to paramiko
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13
[WARNING]: Collection ansible.utils does not support Ansible version 2.13.13

```

### Verified recovered (2026-12-15 09:00:26)

Time to recover: 97 seconds after 3 attempt(s).

