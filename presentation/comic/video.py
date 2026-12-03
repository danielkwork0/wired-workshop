import subprocess
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
D, F, FPS, N = 6.8, 0.6, 30, 6
frames = int(D * FPS)

args = [FF, "-y", "-loglevel", "error"]
filt = []
for i in range(1, N + 1):
    args += ["-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", f"p{i}.png"]
    filt.append(f"[{i - 1}:v]scale=3840:2160,zoompan=z='1+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d=1:s=1920x1080:fps={FPS},setsar=1,format=yuv420p[v{i}]")
prev, off = "[v1]", 0.0
for i in range(2, N + 1):
    off += D - F
    filt.append(f"{prev}[v{i}]xfade=transition=fade:duration={F}:offset={off:.2f}[x{i}]")
    prev = f"[x{i}]"
total = off + D
filt.append(f"{prev}fade=t=in:st=0:d=0.5,fade=t=out:st={total - 0.8:.2f}:d=0.8[out]")
args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-c:v", "libx264", "-preset", "medium",
         "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "comic.mp4"]
subprocess.run(args, check=True)
print(f"{total:.1f} s")
