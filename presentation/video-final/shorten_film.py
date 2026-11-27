"""Scurtează montajul aprobat prin retimare continuă și refacerea mixului audio."""

import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np


def sections(config):
    result = []
    cursor = 0.0
    for item in config["sections"]:
        row = dict(item)
        length = row["source_end"] - row["source_start"]
        ramp = min(config["ramp_source_seconds"], length / 4)
        ratio = (row["output_duration"] - ramp) / (length - ramp)
        assert ratio > 0, row
        row.update(output_start=cursor, length=length, ramp=ramp, ratio=ratio)
        cursor += row["output_duration"]
        result.append(row)
    assert abs(cursor - config["duration"]) < 1e-7
    assert result[0]["source_start"] == 0
    assert result[-1]["source_end"] == config["source_duration"]
    assert all(a["source_end"] == b["source_start"] for a, b in zip(result, result[1:]))
    return result


def local_time(u, row):
    """Integrala vitezei temporale, cu derivată unitară la ambele capete."""
    ramp, ratio, length = row["ramp"], row["ratio"], row["length"]

    def opening(x):
        return x + (ratio - 1) * (x**3 / ramp**2 - x**4 / (2 * ramp**3))

    middle = ratio * u + (1 - ratio) * ramp / 2
    ending = row["output_duration"] - opening(length - u)
    return np.where(u < ramp, opening(u), np.where(u > length - ramp, ending, middle))


def mapped_time(t, rows):
    t = np.asarray(t, dtype=np.float64)
    output = np.zeros_like(t)
    for row in rows:
        inside = (t >= row["source_start"]) & (t <= row["source_end"])
        u = np.clip(t - row["source_start"], 0, row["length"])
        output = np.where(inside, row["output_start"] + local_time(u, row), output)
    return output


def pts_expression(rows):
    expression = str(rows[-1]["output_start"] + rows[-1]["output_duration"])
    for row in reversed(rows):
        start, end, ramp, ratio, length = [
            row[key] for key in ["source_start", "source_end", "ramp", "ratio", "length"]
        ]
        u = f"(T-{start:.9f})"
        v = f"({length:.9f}-{u})"

        def opening(x):
            return f"({x}+({ratio - 1:.12f})*(pow({x},3)/{ramp**2:.12f}-pow({x},4)/{2 * ramp**3:.12f}))"

        middle = f"({ratio:.12f}*{u}+{(1 - ratio) * ramp / 2:.12f})"
        ending = f"({row['output_duration']:.9f}-{opening(v)})"
        value = f"({row['output_start']:.9f}+if(lt({u},{ramp}),{opening(u)},if(gt({u},{length - ramp}),{ending},{middle})))"
        expression = f"if(lt(T,{end:.9f}),{value},{expression})"
    return f"({expression})/TB"


def retime_effects(source, output, config, rows):
    with wave.open(str(source), "rb") as wav:
        assert wav.getsampwidth() == 2 and wav.getnchannels() == 2
        rate = wav.getframerate()
        audio = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").reshape(-1, 2)
    grid = np.linspace(0, config["source_duration"], int(config["source_duration"] * 1000) + 1)
    mapped = mapped_time(grid, rows)
    assert np.all(np.diff(mapped) > 0)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        total = round(config["duration"] * rate)
        for offset in range(0, total, rate):
            t = np.arange(offset, min(offset + rate, total)) / rate
            positions = np.interp(t, mapped, grid) * rate
            lo = np.clip(positions.astype(np.int64), 0, len(audio) - 2)
            fraction = np.clip(positions - lo, 0, 1)[:, None]
            samples = audio[lo] * (1 - fraction) + audio[lo + 1] * fraction
            fade = np.clip((config["duration"] - t) / 0.35, 0, 1)
            wav.writeframes(np.rint(samples * fade[:, None]).astype("<i2").tobytes())


def music_envelope(rows):
    a, b, c, d = [float(mapped_time(t, rows)) for t in [95.5, 96, 99.8, 100.6]]
    food = f"if(lt(t,{a}),1,if(lt(t,{b}),1-(t-{a})*{0.32 / (b - a)},if(lt(t,{c}),0.68,if(lt(t,{d}),0.68+(t-{c})*{0.32 / (d - c)},1))))"
    return (
        "if(lt(t,4.2),0.85,if(lt(t,4.7),0.85-(t-4.2)*0.5,"
        "if(lt(t,11.5),0.6,if(lt(t,12.3),0.6+(t-11.5)*0.5," + food + "))))"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--manifest", default="edit-scurt.json")
    parser.add_argument("--out", default="GetFit-prezentare-scurta.mp4")
    parser.add_argument("--crf", type=int, default=18)
    args = parser.parse_args()
    project = args.project.resolve()
    config = json.loads((project / args.manifest).read_text(encoding="utf-8"))
    paths = {}
    for name in ["video", "effects", "music"]:
        path = Path(config[name])
        paths[name] = path if path.is_absolute() else project / path
        assert paths[name].is_file(), paths[name]
    output = project / args.out
    assert output.resolve() != paths["video"].resolve()
    rows = sections(config)
    effects = project / "GetFit-efecte-scurt.wav"
    retime_effects(paths["effects"], effects, config, rows)
    duration = config["duration"]
    filters = (
        f"[0:v]settb=AVTB,setpts='{pts_expression(rows)}',fps={config['fps']},format=yuv420p[v];\n"
        "[1:a]asetpts=PTS-STARTPTS[s];\n"
        f"[2:a]atrim=duration={duration},asetpts=PTS-STARTPTS,loudnorm=I=-17:TP=-3:LRA=9,"
        f"volume='{music_envelope(rows)}':eval=frame,afade=t=in:d=0.6,afade=t=out:st={duration - 1.5}:d=1.5[m];\n"
        "[s][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=false:latency=true[a]"
    )
    script = project / "render.ffscript"
    script.write_text(filters, encoding="utf-8")
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-threads",
        "2",
        "-i",
        str(paths["video"]),
        "-i",
        str(effects),
        "-ss",
        str(config["music_start"]),
        "-i",
        str(paths["music"]),
        "-filter_complex_script",
        str(script),
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        str(args.crf),
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-t",
        str(duration),
        "-movflags",
        "+faststart",
        "-progress",
        str(project / "render-progress.txt"),
        "-y",
        str(output),
    ]
    subprocess.run(command, check=True)
    print(output, flush=True)


if __name__ == "__main__":
    main()
