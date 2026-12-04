"""Install a netplan profile on the car Pi. The Wi-Fi credentials stay out of the repo.

Usage: uv run --no-project python deploy/netplan_profile.py [--check] [--list] PROFILE
  (make netplan PROFILE=<name>, make netplan-check PROFILE=<name>)

PROFILE is deploy/car/netplan/<PROFILE>.yaml.in. Each ${NAME} field in it is asked at run time.
A field that ends in _PSK is a password: it is not shown and is asked two times.

Steps:
  1. Ask and check the values. Render the profile.
  2. Check the result with "netplan generate --root-dir" in a private temp folder (no root).
     --check stops here and changes nothing. It also accepts a DRAFT profile.
     Before step 3: NetworkManager must run, and the SSH session must not use wlan0.
  3. Back up /etc/netplan/*.yaml to ~/.local/state/rccar/netplan-backup/<time>/ (mode 600).
  4. Install /etc/netplan/90-rccar.yaml, remove the other files, disable the cloud-init
     network config, and run "netplan apply".
  5. Ask for confirmation. Without "y" in 120 s, restore the backup and run "netplan apply".
Steps 3-5 use sudo. Standard library only.
"""

import argparse
import getpass
import json
import os
import re
import select
import shutil
import signal
import string
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROFILES = Path(__file__).resolve().parent / 'car' / 'netplan'
TARGET = Path('/etc/netplan/90-rccar.yaml')
CLOUD_INIT_OFF = Path('/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg')
BACKUP_ROOT = Path.home() / '.local' / 'state' / 'rccar' / 'netplan-backup'
CONFIRM_SECONDS = 120
NAME_RE = re.compile(r'^[a-z0-9][a-z0-9-]*$')
PSK_RE = re.compile(r'^[\x20-\x7e]{8,63}$|^[0-9A-Fa-f]{64}$')  # WPA passphrase or raw hex PSK


class ProfileError(Exception):
    """A profile or a value is not usable. The message tells the user what to fix."""


def list_profiles(folder=PROFILES):
    return sorted(p.name.removesuffix('.yaml.in') for p in Path(folder).glob('*.yaml.in'))


def load_template(folder, name, allow_draft=False):
    if not NAME_RE.match(name):
        raise ProfileError(f'bad profile name: {name!r}')
    path = Path(folder) / f'{name}.yaml.in'
    if not path.is_file():
        raise ProfileError(f'no profile {name!r}. Profiles: {", ".join(list_profiles(folder))}')
    text = path.read_text()
    if not allow_draft and re.search(r'^# DRAFT', text, re.MULTILINE):
        raise ProfileError(f'{path} is a DRAFT. Confirm its values first (see the file header).')
    return text


def fields(template):
    return string.Template(template).get_identifiers()


def is_secret(field):
    return field.endswith('_PSK')


def check_value(field, value):
    if is_secret(field):
        if not PSK_RE.match(value):
            raise ProfileError(f'{field}: use 8-63 printable ASCII characters, or 64 hex digits')
        return
    if not 1 <= len(value.encode()) <= 32 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ProfileError(f'{field}: an SSID has 1-32 bytes and no control characters')


def check_values(values):
    ssids = [v for k, v in values.items() if k.endswith('_SSID')]
    if len(ssids) != len(set(ssids)):
        raise ProfileError('two networks have the same SSID. Each network needs its own SSID.')


def render(template, values):
    # JSON strings are valid YAML double-quoted scalars, so quotes, colons and # stay literal.
    # ensure_ascii=False: YAML cannot decode the surrogate pairs that JSON uses for emoji.
    return string.Template(template).substitute(
        {k: json.dumps(v, ensure_ascii=False) for k, v in values.items()})


def is_yes(answer):
    return answer.strip().lower() in ('y', 'yes')


def ssh_over(ssh_connection, addresses):
    """True if the SSH session (value of $SSH_CONNECTION) ends on one of the addresses."""
    parts = ssh_connection.split()
    return len(parts) == 4 and parts[2] in addresses


def wlan0_addresses():
    r = subprocess.run(['ip', '-o', 'addr', 'show', 'dev', 'wlan0'], check=False, capture_output=True, text=True)
    return [w.split('/')[0] for line in r.stdout.splitlines() for w in line.split()[3:4]]


def preflight():
    """Refuse a change that cannot work or that cuts off this session."""
    if not shutil.which('nmcli') or subprocess.run(
            ['systemctl', 'is-active', '--quiet', 'NetworkManager'], check=False).returncode != 0:
        raise ProfileError('NetworkManager is not installed or not running. wlan0 needs it.')
    if ssh_over(os.environ.get('SSH_CONNECTION', ''), wlan0_addresses()):
        raise ProfileError('this SSH session uses wlan0, which the change drops. Use the eth0 cable or a console.')


def ask(field):
    while True:
        if is_secret(field):
            value = getpass.getpass(f'{field} (hidden): ')
            if getpass.getpass(f'{field} again: ') != value:
                print('ERROR: the two values are not the same. Try again.')
                continue
        else:
            value = input(f'{field}: ')
        try:
            check_value(field, value)
            return value
        except ProfileError as e:
            print(f'ERROR: {e}')


def netplan_check(text, workdir):
    """Run netplan generate on the rendered text in a fake root. Raise ProfileError on failure."""
    etc = Path(workdir) / 'etc' / 'netplan'
    etc.mkdir(parents=True)
    path = etc / TARGET.name
    path.write_text(text)
    path.chmod(0o600)
    if not shutil.which('netplan'):
        raise ProfileError('netplan is not installed on this host')
    r = subprocess.run(['netplan', 'generate', '--root-dir', str(workdir)], check=False, capture_output=True, text=True)
    if r.returncode != 0:
        raise ProfileError(f'netplan generate failed:\n{r.stdout}{r.stderr}')
    return path


def sudo(*args, **kw):
    return subprocess.run(['sudo', *args], check=True, **kw)


def backup(dest):
    dest.mkdir(parents=True, mode=0o700)
    saved = sorted(Path('/etc/netplan').glob('*.yaml'))
    for f in saved:
        out = dest / f.name
        out.touch(mode=0o600)
        out.write_bytes(sudo('cat', str(f), capture_output=True).stdout)
    return [dest / f.name for f in saved]


def install(rendered, saved, cloud_off_existed):
    sudo('install', '-m', '600', '-o', 'root', '-g', 'root', str(rendered), str(TARGET))
    for f in saved:
        if f.name != TARGET.name:
            sudo('rm', '-f', f'/etc/netplan/{f.name}')
    if CLOUD_INIT_OFF.parent.is_dir() and not cloud_off_existed:
        sudo('tee', str(CLOUD_INIT_OFF), input='network: {config: disabled}\n', text=True, stdout=subprocess.DEVNULL)


def restore(saved, cloud_off_existed):
    sudo('rm', '-f', str(TARGET))
    for f in saved:
        sudo('install', '-m', '600', '-o', 'root', '-g', 'root', str(f), f'/etc/netplan/{f.name}')
    if not cloud_off_existed:
        sudo('rm', '-f', str(CLOUD_INIT_OFF))
    sudo('netplan', 'apply')


def confirmed(seconds=CONFIRM_SECONDS):
    print(f'Keep this network config? Type y and Enter within {seconds} s. Any other answer rolls it back.')
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        ready, _, _ = select.select([sys.stdin], [], [], left)
        if ready:
            return is_yes(sys.stdin.readline())  # EOF ('') = session lost = roll back
    return False


def main(argv=None):
    p = argparse.ArgumentParser(description='Install a netplan profile on the car Pi.')
    p.add_argument('profile', nargs='?')
    p.add_argument('--check', action='store_true', help='render and check only; change nothing')
    p.add_argument('--list', action='store_true', help='list the profiles')
    a = p.parse_args(argv)
    if a.list or not a.profile:
        print('\n'.join(list_profiles()))
        return 0 if a.list else 2
    try:
        template = load_template(PROFILES, a.profile, allow_draft=a.check)
        values = {f: ask(f) for f in fields(template)}
        check_values(values)
        text = render(template, values)
        with tempfile.TemporaryDirectory(prefix='rccar-netplan-') as tmp:
            rendered = netplan_check(text, tmp)
            print(f'OK   netplan generate accepts profile {a.profile}')
            if a.check:
                return 0
            preflight()
            signal.signal(signal.SIGHUP, signal.SIG_IGN)  # a lost SSH session must not stop the rollback
            dest = BACKUP_ROOT / time.strftime('%Y%m%d-%H%M%S')
            saved = backup(dest)
            print(f'OK   backup: {dest}')
            cloud_off_existed = CLOUD_INIT_OFF.exists()
            try:
                install(rendered, saved, cloud_off_existed)
                sudo('netplan', 'apply')
                keep = confirmed()
            except (subprocess.CalledProcessError, KeyboardInterrupt):
                keep = False
            if not keep:
                try:
                    restore(saved, cloud_off_existed)
                except subprocess.CalledProcessError as e:
                    print(f'ERROR: rollback failed at: {" ".join(map(str, e.cmd))}. Backup: {dest}. '
                          f'Copy its files to /etc/netplan/ (sudo install -m 600), remove {TARGET.name}, '
                          'run sudo netplan apply.', file=sys.stderr)
                    return 1
                print(f'WARN rolled back to the backup in {dest}')
                return 1
            print(f'OK   profile {a.profile} is active: {TARGET}')
            return 0
    except ProfileError as e:
        print(f'ERROR: {e}', file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        print(f'ERROR: command failed: {" ".join(map(str, e.cmd))}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
