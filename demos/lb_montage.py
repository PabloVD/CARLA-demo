"""V5.8 - Leaderboard montage: segments of several filmed runs, sped up and labelled.

Run A is the full clean route (captures/v58_leaderboard_clean/full.mp4); run B is the signalised
left turn alone with another Traffic Manager seed (v58_left_turn.sh). Each segment is cut from a
run's real-time film, sped up, and labelled "<scenario> · run X"; a card can follow a segment.

  python3 lb_montage.py --run-b ../captures/v58_left_turn_seed1/full.mp4 --b-start 20 --b-len 40

Segment times are video seconds of the real-time film (see <clip>.events.txt / .track.csv).
"""
import argparse
import os
import subprocess

DEMO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_A = os.path.join(DEMO_ROOT, 'captures/v58_leaderboard_clean/full.mp4')
FONT = subprocess.run(['fc-match', '-f', '%{file}', 'DejaVu Sans:bold'], capture_output=True, text=True).stdout


def esc(s):
    return s.replace('\\', '\\\\').replace(':', r'\:').replace("'", '’').replace(',', r'\,')


def label(text, y=36, size=46, colour='white'):
    return ("drawtext=fontfile=%s:text='%s':x=40:y=%d:fontsize=%d:fontcolor=%s:box=1:boxcolor=black@0.6:boxborderw=14"
            % (FONT, esc(text), y, size, colour))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--run-b', required=True)
    p.add_argument('--b-start', type=float, required=True)
    p.add_argument('--b-len', type=float, required=True)
    p.add_argument('--b-verdict', default='run B: passes the turn, no collision')
    p.add_argument('--out', default=os.path.join(DEMO_ROOT, 'clips/V5.8_leaderboard_montage.mp4'))
    a = p.parse_args()

    # (source, start, length, speed, [(t_from_segment_start, text)], sub-label, sub colour)
    segs = [
        (RUN_A, 0, 30, 4, [(0, '1  Parking exit · run A')], 'touches the parked car pulling out', '0xff5a5a'),
        (RUN_A, 96, 30, 4, [(0, '2  Left turn at a traffic light · run A')], 'turns into the crossing car', '0xff5a5a'),
        ('card', 0, 3, 1, [], 'Run A: both cars stuck for 4 min, until the scenario timed out', None),
        (a.run_b, a.b_start, a.b_len, 4, [(0, '2  Left turn at a traffic light · run B (other traffic)')],
         a.b_verdict, '0xffc04d'),
        (RUN_A, 376, 109, 8, [(0, 'Run A continues'), (48, '3  Right turn, no traffic light · run A'),
                              (95, '4  Left turn, no traffic light · run A')], None, None),
    ]
    inputs, chains, n = [], [], 0
    for i, (src, start, length, speed, labels, sub, colour) in enumerate(segs):
        if src == 'card':
            inputs += ['-f', 'lavfi', '-t', str(length), '-i', 'color=c=0x111111:s=1920x1080:r=20']
            chains.append('[%d:v]settb=1/20,%s[s%d]' % (n, label(sub, y=500, size=48).replace('x=40', 'x=(w-text_w)/2'), i))
        else:
            inputs += ['-ss', str(start), '-t', str(length), '-i', src]
            f = ['setpts=(PTS-STARTPTS)/%g' % speed, 'fps=20', 'scale=1920:1080', 'settb=1/20']
            out_len = length / speed
            for k, (t0, text) in enumerate(labels):
                t1 = labels[k + 1][0] if k + 1 < len(labels) else length
                f.append(label(text) + ":enable='between(t,%.2f,%.2f)'" % (t0 / speed, t1 / speed))
            if sub:
                f.append(label(sub, y=112, size=38, colour=colour))
            f.append(label('%gx' % speed, size=34).replace('x=40', 'x=w-text_w-40'))
            chains.append('[%d:v]%s[s%d]' % (n, ','.join(f), i))
            segs[i] = (src, start, out_len, speed, labels, sub, colour)
        n += 1
    joined = ''.join('[s%d]' % i for i in range(len(segs)))
    chains.append('%sconcat=n=%d:v=1:a=0,format=yuv420p[out]' % (joined, len(segs)))
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(chains), '-map', '[out]',
                    '-c:v', 'libx264', '-crf', '18', '-r', '20', a.out], check=True)
    print('[lb_montage] %s, %.1f s' % (a.out, sum(s[2] for s in segs)))


if __name__ == '__main__':
    main()
