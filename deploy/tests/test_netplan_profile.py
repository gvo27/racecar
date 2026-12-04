"""deploy/netplan_profile.py: profile templates -> netplan YAML. No root, no network change."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import netplan_profile as n

PROFILES = Path(__file__).resolve().parents[1] / 'car' / 'netplan'


def test_profiles_list_has_car_wifi_and_draft():
    assert {'car-wifi', 'hotspot-eth-lidar'} <= set(n.list_profiles(PROFILES))


def test_car_wifi_asks_for_home_and_lidar_values_only():
    names = n.fields(n.load_template(PROFILES, 'car-wifi'))
    assert names == ['HOME_SSID', 'HOME_PSK', 'LIDAR_SSID']


def test_secret_fields_are_the_psk_fields():
    assert n.is_secret('HOME_PSK') and not n.is_secret('HOME_SSID')


def test_render_quotes_values_so_yaml_special_chars_stay_literal():
    psk = 'a"b\\c: #d&e'
    text = n.render('pw: $HOME_PSK\n', {'HOME_PSK': psk})
    assert text == f'pw: {json.dumps(psk)}\n'


def test_render_fills_every_field_of_car_wifi():
    text = n.render(n.load_template(PROFILES, 'car-wifi'),
                    {'HOME_SSID': 'Home', 'HOME_PSK': 'password123', 'LIDAR_SSID': 'SLAMWARE-X'})
    assert '$' not in text
    assert '"Home":' in text and '"SLAMWARE-X":' in text and '"password123"' in text


@pytest.mark.parametrize('ssid', ['', 'x' * 33, 'é' * 17, 'a\nb'])
def test_bad_ssid_is_refused(ssid):
    with pytest.raises(n.ProfileError):
        n.check_value('HOME_SSID', ssid)


@pytest.mark.parametrize('psk', ['short12', 'x' * 64, 'x' * 70, 'pässwörter', 'tab\there'])
def test_bad_psk_is_refused(psk):
    with pytest.raises(n.ProfileError):
        n.check_value('HOME_PSK', psk)


@pytest.mark.parametrize('psk', ['8chars!!', 'x' * 63, 'a' * 32 + 'F' * 32])
def test_good_psk_is_accepted(psk):
    n.check_value('HOME_PSK', psk)


def test_good_ssid_is_accepted():
    n.check_value('LIDAR_SSID', 'SLAMWARE-D22981')


def test_draft_profile_is_refused():
    with pytest.raises(n.ProfileError, match='DRAFT'):
        n.load_template(PROFILES, 'hotspot-eth-lidar')


def test_draft_profile_loads_when_allowed():
    assert 'HOTSPOT_PSK' in n.fields(n.load_template(PROFILES, 'hotspot-eth-lidar', allow_draft=True))


def test_unknown_profile_is_refused():
    with pytest.raises(n.ProfileError, match='no profile'):
        n.load_template(PROFILES, 'nope')


def test_path_in_profile_name_is_refused():
    with pytest.raises(n.ProfileError):
        n.load_template(PROFILES, '../car/netplan/car-wifi')


def test_render_keeps_non_ascii_ssid_literal():
    assert n.render('s: $HOTSPOT_SSID\n', {'HOTSPOT_SSID': 'Phone 📱'}) == 's: "Phone 📱"\n'


def test_same_ssid_for_two_networks_is_refused():
    with pytest.raises(n.ProfileError, match='same SSID'):
        n.check_values({'HOME_SSID': 'Net', 'HOME_PSK': 'password123', 'LIDAR_SSID': 'Net'})


def test_different_ssids_are_accepted():
    n.check_values({'HOME_SSID': 'Home', 'HOME_PSK': 'password123', 'LIDAR_SSID': 'SLAMWARE-X'})


@pytest.mark.parametrize('answer,keep', [('y\n', True), ('Yes\n', True), (' Y \n', True),
                                         ('\n', False), ('n\n', False), ('', False)])
def test_confirmation_answer(answer, keep):
    assert n.is_yes(answer) is keep


def test_ssh_over_wlan0_is_detected():
    assert n.ssh_over('192.0.2.5 5000 198.51.100.20 22', ['198.51.100.20'])
    assert not n.ssh_over('192.0.2.5 5000 203.0.113.7 22', ['198.51.100.20'])
    assert not n.ssh_over('', ['198.51.100.20'])
