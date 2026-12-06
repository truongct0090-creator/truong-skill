import shutil
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from animstudio.project import FilmProject, validate_project

def render_project(project: FilmProject, output: Path, fps: int | None = None) -> Path:
    validate_project(project)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg must be installed and available on PATH")
    fps = fps or project.fps
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="animstudio-") as temp:
        frame_dir = Path(temp)
        index = 0
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": project.width, "height": project.height})
            for scene in project.scenes:
                svg = scene.svg.read_text(encoding="utf-8")
                page.set_content(f'<html><body style="margin:0;overflow:hidden"><div>{svg}</div></body></html>')
                page.locator("svg").evaluate("(s,d)=>{s.setAttribute('width',d.w);s.setAttribute('height',d.h)}", {"w": project.width, "h": project.height})
                for frame in range(max(1, round(scene.duration * fps))):
                    t = frame / fps
                    page.locator("svg").evaluate("(s,t)=>{if(s.setCurrentTime)s.setCurrentTime(t);document.getAnimations().forEach(a=>{try{a.currentTime=t*1000}catch(e){}})}", t)
                    page.screenshot(path=str(frame_dir / f"frame_{index:08d}.png"))
                    index += 1
            browser.close()
        command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(fps), "-i", str(frame_dir / "frame_%08d.png"), "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(output)]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr.strip())
    return output
