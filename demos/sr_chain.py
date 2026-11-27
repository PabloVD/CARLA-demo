"""V5.6 - chain ScenarioRunner clips into one labelled montage.

Each segment is trimmed, labelled with the scenario name and its verdict (from the criteria
summary), normalised to 1920x1080 @ 20 fps, and joined to the next with a short cross-fade.

  python3 sr_chain.py --out ../clips/V5.6_scenario_runner_chain.mp4

Edit SEGMENTS below to change the cut (clip path relative to the repo root, start s, length s).
"""
import argparse
import os
import subprocess

DEMO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (clip, scenario label, verdict, start, length)
SEGMENTS = [
    ('clips/src/V5.6_FollowLeadingVehicle_1.mp4', 'FollowLeadingVehicle', 'SUCCESS', 12, 12),
    ('clips/V5.6_object_crossing.mp4', 'DynamicObjectCrossing', 'SUCCESS', 0, 10.5),
    # dropped 2026-11-26: event not visible (ambulance crosses mid-turn / cut-in beside, not ahead)
    #('clips/src/V5.6_OppositeVehicleRunningRedLight_1.mp4', 'OppositeVehicleRunningRedLight', 'SUCCESS', 1, 10),
    ('clips/src/V5.6_OppositeVehicleRunningRedLight_4.mp4', 'OppositeVehicleRunningRedLight', 'SUCCESS', 1.5, 8),
    ('clips/src/V5.6_SignalizedJunctionLeftTurn_1.mp4', 'SignalizedJunctionLeftTurn', 'SUCCESS', 3, 10),
    # dropped 2026-11-26: event not visible (ambulance crosses mid-turn / cut-in beside, not ahead)
    #('clips/src/V5.6_StaticCutIn_1.mp4', 'StaticCutIn', 'SUCCESS', 2, 12),
    ('clips/src/V5.6_VehicleTurningRight_1.mp4', 'VehicleTurningRight', 'FAILURE: collision', 15, 8),
    ('clips/src/V5.6_VehicleOpensDoorTwoWays_1.mp4', 'VehicleOpensDoorTwoWays', 'FAILURE: collision', 1, 9),
]
FADE = 0.5
FONT = subprocess.run(['fc-match', '-f', '%{file}', 'DejaVu Sans:bold'], capture_output=True, text=True).stdout


def esc(s):
    return s.replace(':', r'\:').replace("'", r"\'")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', default=os.path.join(DEMO_ROOT, 'clips/V5.6_scenario_runner_chain.mp4'))
    a = p.parse_args()
    inputs, chains = [], []
    for i, (clip, name, verdict, start, length) in enumerate(SEGMENTS):
        inputs += ['-ss', str(start), '-t', str(length), '-i', os.path.join(DEMO_ROOT, clip)]
        colour = '0x3ddc84' if verdict.startswith('SUCCESS') else '0xff5a5a'
        chains.append(
            '[%d:v]scale=1920:1080,fps=20,settb=1/20,setpts=PTS-STARTPTS,'
            "drawtext=fontfile=%s:text='%s':x=40:y=36:fontsize=46:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=14,"
            "drawtext=fontfile=%s:text='%s':x=40:y=112:fontsize=38:fontcolor=%s:box=1:boxcolor=black@0.6:boxborderw=12[s%d]"
            % (i, FONT, esc('%d/%d  %s' % (i + 1, len(SEGMENTS), name)), FONT, esc(verdict), colour, i))
    # cross-fade chain
    off, last = 0.0, '[s0]'
    for i in range(1, len(SEGMENTS)):
        off += SEGMENTS[i - 1][4] - FADE
        chains.append('%s[s%d]xfade=transition=fade:duration=%s:offset=%.2f[x%d]' % (last, i, FADE, off, i))
        last = '[x%d]' % i
    chains.append('%sformat=yuv420p[out]' % last)
    cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(chains),
                                                      '-map', '[out]', '-c:v', 'libx264', '-crf', '18', '-r', '20', a.out]
    subprocess.run(cmd, check=True)
    print('[sr_chain] %s (%d segments)' % (a.out, len(SEGMENTS)))


if __name__ == '__main__':
    main()
