# Plan: netplan profiles for the car Pi

Status: active (step 5 is user-run on the Pi)

## Problem
The Pi Wi-Fi config is two merged files: `50-cloud-init.yaml` (home Wi-Fi) and `60-mapper.yaml` (the LiDAR AP, metrics). Netplan on networkd has no access-point priority. When both APs are in range, `wpa_supplicant` picks one by its own ranking. So the Pi can join the LiDAR AP at home and lose internet. The config is also not in version control.

## Goal
- Profile `car-wifi`: wlan0 joins the home Wi-Fi first, then the LiDAR AP, else nothing. The LiDAR AP never gets the default route. eth0 is the internet fallback.
- Profile `hotspot-eth-lidar` (draft): wlan0 = mobile hotspot, eth0 = LiDAR only. Disabled until its values are confirmed.
- The profile templates are in git. The Wi-Fi credentials are not: the script asks for them at run time.

## Design
- wlan0 uses the NetworkManager renderer: `connection.autoconnect-priority` and `ipv4.never-default` through `networkmanager.passthrough`. eth0 stays on networkd. Checked with `netplan generate --root-dir` on netplan 1.1.2.
- Templates: `deploy/car/netplan/<profile>.yaml.in` (`string.Template` names). A template with a `# DRAFT` line is refused.
- Script: `deploy/netplan_profile.py` (standard library). Steps: ask the values, check them, render, check with `netplan generate --root-dir` in a private temp folder, back up `/etc/netplan/*.yaml` outside the repo, install `/etc/netplan/90-rccar.yaml`, remove the other files, disable the cloud-init network config, `netplan apply`, and roll back if the user does not confirm in 120 s.
- `make netplan PROFILE=<name>`; `make netplan-check PROFILE=<name>` renders and checks only (no root).

## Steps
1. Tests: render, value checks, draft refusal, profile list (`deploy/tests/test_netplan_profile.py`).
2. Script and templates.
3. Make targets, `docs/setup.md` networking section.
4. `make checks`; `make netplan-check` for both profiles; review.
5. User-run on the Pi: `make netplan PROFILE=car-wifi`, then `nmcli dev wifi list`, `ip route`.
