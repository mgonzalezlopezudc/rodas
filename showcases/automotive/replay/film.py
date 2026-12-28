#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Render two recorded runs on a common clock using the offline player's artwork."""

import argparse
import base64
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS = 20
# Case indexes and simulation times (seconds) at each edit point in the film.
# Repeated times hold the frame without changing the displayed simulation clock.
FILMS = {
    "roadworks": ("Twenty milliseconds apart", [0, 1],
                  [(0, 1.15), (3, 1.95), (4.5, 2.0), (6.5, 2.1), (8, 2.1),
                   (11, 2.7), (12, 2.8), (14, 2.8)]),
    "merge": ("Who takes the shared lane?", [1, 2],
              [(0, 5), (4, 9.9), (5, 10.1), (6, 10.2), (8, 11.3), (9, 11.3),
               (12, 16.3), (14, 19.3), (16, 19.3)]),
    "trailer": ("One more packet", [1, 2],
                [(0, .195), (2, .205), (4, .215), (5, .215), (7, .225), (8, .225),
                 (10, .243), (11, .243), (13, .30), (14, .4), (16, .421), (18, .421)]),
}

COMPOSE = """
const film = document.createElement('canvas');
film.width = 1344;
film.height = 880;
const pen = film.getContext('2d');
window.frameAt = ([title, indexes, t]) => {
    pen.fillStyle = '#0a2236';
    pen.fillRect(0,0,1344,880);
    function text(message, x, y, size, color, weight=600) {
        pen.font = weight+' '+size+'px system-ui, sans-serif';
        pen.fillStyle = color;
        pen.fillText(message,x,y);
    }
    text(title,30,51,34,foam);
    pen.textAlign = 'right';
    text(scene.clock(t),1312,51,34,sun);
    pen.textAlign = 'left';
    indexes.forEach((index,row) => {
        const run = runs[index], y = 78 + row * 402;
        const {values} = scene.draw(run,t);
        pen.drawImage(surface,344,y,1000,400);
        pen.fillStyle = '#14374c';
        pen.fillRect(0,y,344,400);
        text(scene.name(run),30,y+55,31,sun,700);
        values.forEach((value,i) => {
            text(scene.labels[i],30,y+112+i*99,22,'#bbd5e0',500);
            text(value,30,y+153+i*99,34,foam,700);
        });
    });
    return film.toDataURL('image/jpeg',.95).split(',')[1];
};
"""


def render(page, study):
    title, indexes, cuts = FILMS[study]
    directory = HERE.parent / study / "doc"
    player = (directory / f"{study}.html").read_text()
    page.set_content(player.replace("})();\n</script>", COMPOSE + "})();\n</script>"))
    cover = page.locator("canvas").evaluate('c => c.toDataURL("image/webp", .93).split(",")[1]')
    (directory / "media" / f"{study}-cover.webp").write_bytes(base64.b64decode(cover))
    destination = directory / "media" / f"{study}-comparison.mp4"
    print(destination, flush=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-vcodec", "mjpeg",
               "-framerate", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "3",
               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", destination]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        previous = None
        for (start, a), (end, b) in zip(cuts, cuts[1:]):
            frames = (end - start) * FPS
            for i in range(int(frames)):
                t = round(a + (b - a) * i / frames, 9)
                if t != previous:
                    jpeg = base64.b64decode(page.evaluate("window.frameAt", [title, indexes, t]))
                    previous = t
                encoder.stdin.write(jpeg)
    if encoder.returncode:
        raise SystemExit(encoder.returncode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", nargs="?", choices=[*FILMS, "all"], default="all")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for study in FILMS if args.study == "all" else [args.study]:
            render(page, study)
        browser.close()


if __name__ == "__main__":
    main()
