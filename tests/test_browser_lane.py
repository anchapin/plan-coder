import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'bin'))
from browser_lane import BrowserLane, LaneConfig


def make_lane(enabled, blood_result, chromium_result, calls):
    def runner(cmd, timeout):
        calls.append(cmd)
        if 'blood' in cmd[0]:
            return blood_result
        return chromium_result
    cfg = LaneConfig(enabled=enabled, blood_binary='blood-browser',
                     chromium_binary='chromium', proxy='http://proxy:3128')
    return BrowserLane(cfg, runner=runner)

def test_flag_off_goes_straight_to_chromium():
    calls = []
    lane = make_lane(False, (0, 'blood md'), (0, '<html>chromium</html>'), calls)
    r = lane.markdown('https://example.com')
    assert r.ok and r.engine == 'chromium' and not r.fell_back
    assert len(calls) == 1 and calls[0][0] == 'chromium'

def test_flag_on_blood_success_no_fallback():
    calls = []
    lane = make_lane(True, (0, '# Blood MD'), (0, '<html></html>'), calls)
    r = lane.markdown('https://example.com')
    assert r.ok and r.engine == 'blood' and r.output == '# Blood MD'
    assert len(calls) == 1
    # proxy is passed explicitly to Blood
    assert '--proxy' in calls[0] and 'http://proxy:3128' in calls[0]
    assert '--no-proxy' in calls[0]

def test_blood_failure_falls_back_to_chromium():
    calls = []
    lane = make_lane(True, (4, 'tls_failed'), (0, '<html>ok</html>'), calls)
    r = lane.text('https://example.com')
    assert r.ok and r.engine == 'chromium' and r.fell_back
    assert len(calls) == 2
    assert '--proxy-server=http://proxy:3128' in calls[1]

def test_both_fail_reports_both_errors():
    calls = []
    lane = make_lane(True, (4, 'blood boom'), (1, 'chromium boom'), calls)
    r = lane.markdown('https://example.com')
    assert not r.ok and r.fell_back
    assert 'blood boom' in r.error and 'chromium boom' in r.error

def test_force_chromium_skips_blood():
    calls = []
    lane = make_lane(True, (0, 'blood'), (0, '<html>login</html>'), calls)
    r = lane.text('https://example.com/login', force_chromium=True)
    assert r.ok and r.engine == 'chromium' and len(calls) == 1

def test_screenshot_blood_args():
    calls = []
    lane = make_lane(True, (0, ''), (0, ''), calls)
    r = lane.screenshot('https://example.com', '/tmp/x.png')
    assert r.ok and r.engine == 'blood'
    assert '-o' in calls[0] and '/tmp/x.png' in calls[0]

def test_config_defaults_disabled():
    cfg = LaneConfig.from_deployment({})
    assert cfg.enabled is False
    cfg2 = LaneConfig.from_deployment({'browser_lane': {'enabled': True, 'blood_binary': 'bb'}})
    assert cfg2.enabled is True and cfg2.blood_binary == 'bb'

def test_form_script_blood_success():
    calls = []
    lane = make_lane(True, (0, 'form done'), (0, ''), calls)
    r = lane.form_script('/tmp/form.blood')
    assert r.ok and r.engine == 'blood' and r.output == 'form done'
    assert len(calls) == 1 and not r.fell_back

def test_form_script_command_shape_and_proxy_note():
    # blood-browser run has no proxy option in v0.1.1 (verified against the
    # pinned binary's --help): the lane must not pass one, and a failure
    # with a proxy configured must say the proxy could not be used.
    calls = []
    lane = make_lane(True, (4, 'ssl boom'), (0, ''), calls)
    r = lane.form_script('/tmp/form.blood')
    assert not r.ok
    cmd = calls[0]
    assert cmd[1] == 'run' and '--proxy' not in cmd
    assert 'no proxy option in v0.1.1' in r.error

def test_form_script_failure_states_no_fallback():
    calls = []
    lane = make_lane(True, (4, 'ssl boom'), (0, ''), calls)
    r = lane.form_script('/tmp/form.blood')
    assert not r.ok and r.fell_back
    assert 'ssl boom' in r.error
    assert 'no Chromium fallback' in r.error
    # the stub never invokes a chromium binary
    assert len(calls) == 1 and 'blood' in calls[0][0]

def test_form_script_force_chromium_is_loud_not_silent():
    calls = []
    lane = make_lane(True, (0, 'blood'), (0, ''), calls)
    r = lane.form_script('/tmp/form.blood', force_chromium=True)
    assert not r.ok and 'no Chromium fallback' in r.error
    assert len(calls) == 0
