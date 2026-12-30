// The banner of the overview: real complaints as an unreadable field of characters. Under the lens they
// become text, and the words that matter light up. That is what the project does.
import { useEffect, useRef } from "react";

const NOISE = "  ..::--==++**##";
const KEY = /^(fraud\w*|scam\w*|stolen|unauthorized|foreclos\w*|repossess\w*|court|lawsuit|attorney|refund\w*|dispute\w*|charged?|charges|debt|never|not|no|denied|refused|closed|locked|threaten\w*|illegal\w*|error|wrong|hardship|afford|late|fees?)$/i;

export function Lens({ texts }: { texts: string[] }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!, pen = canvas.getContext("2d")!;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const cw = 9, ch = 18;
    let width = 0, height = 0, cols = 0, rows = 0, frame = 0, visible = true;
    let grid: string[] = [], keys: boolean[][] = [];
    const lens = { x: 0, y: 0 }, goal = { x: 0, y: 0, until: 0 };

    function layout() {
      const scale = Math.min(2, window.devicePixelRatio || 1);
      width = canvas.clientWidth; height = canvas.clientHeight;
      canvas.width = width * scale; canvas.height = height * scale;
      pen.setTransform(scale, 0, 0, scale, 0, 0);
      cols = Math.ceil(width / cw); rows = Math.ceil(height / ch);
      const words = texts.join("  ").replace(/\[\w+\]/g, "").split(/\s+/);
      grid = []; keys = [];
      for (let i = 0; grid.length < rows && words.length; ) {
        let line = ""; const marks: boolean[] = [];
        while (line.length < cols) {
          const word = words[i++ % words.length], key = KEY.test(word.replace(/[^\w]/g, ""));
          for (let k = 0; k <= word.length; k++) marks.push(key && k < word.length);
          line += word + " ";
        }
        grid.push(line); keys.push(marks);
      }
      lens.x ||= width * 0.8; lens.y ||= height * 0.44;
    }

    function paint(time: number) {
      const t = still ? 0 : time / 1000, radius = Math.min(150, height * 0.4, width * 0.21);
      if (time > goal.until) { // nobody is moving the mouse: the lens reads by itself
        goal.x = width * (0.8 + 0.09 * Math.sin(t * 0.31)); goal.y = height * (0.44 + 0.1 * Math.sin(t * 0.47)); // away from the title
      }
      const ease = still ? 1 : 0.07;
      lens.x += (goal.x - lens.x) * ease; lens.y += (goal.y - lens.y) * ease;
      pen.clearRect(0, 0, width, height);
      pen.textBaseline = "middle";
      for (let r = 0; r < rows; r++)
        for (let c = 0; c < cols; c++) {
          const x = c * cw, y = r * ch + ch / 2, d = Math.hypot(x + cw / 2 - lens.x, y - lens.y);
          if (d < radius) {
            const key = keys[r]?.[c];
            pen.font = `${key ? 700 : 400} 15px "JetBrains Mono"`;
            pen.fillStyle = key ? "#1ed760" : `rgba(255,255,255,${0.95 - 0.45 * (d / radius) ** 3})`;
            pen.fillText(grid[r]?.[c] ?? "", x, y);
          } else {
            const wave = Math.sin(c * 0.13 + t * 0.6) + Math.sin(r * 0.31 - t * 0.4) + Math.sin((c + r * 2) * 0.07 + t * 0.3);
            const shade = NOISE[Math.floor(((wave + 3) / 6) * (NOISE.length - 0.01))];
            if (shade === " ") continue;
            pen.font = '400 13px "JetBrains Mono"';
            pen.fillStyle = `rgba(179,179,179,${0.07 + 0.16 * ((wave + 3) / 6)})`;
            pen.fillText(shade, x, y);
          }
        }
      pen.lineWidth = 3; pen.strokeStyle = "#1ed760";
      pen.beginPath(); pen.arc(lens.x, lens.y, radius, 0, 7); pen.stroke();
      const a = 0.78, hx = Math.cos(a), hy = Math.sin(a);
      pen.lineWidth = 9; pen.lineCap = "round"; pen.beginPath();
      pen.moveTo(lens.x + hx * (radius + 8), lens.y + hy * (radius + 8));
      pen.lineTo(lens.x + hx * (radius + 44), lens.y + hy * (radius + 44)); pen.stroke();
      if (!still && visible) frame = requestAnimationFrame(paint);
    }

    const move = (e: PointerEvent) => {
      const box = canvas.getBoundingClientRect();
      goal.x = e.clientX - box.left; goal.y = e.clientY - box.top; goal.until = performance.now() + 2500;
    };
    const start = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(paint); };
    const resize = new ResizeObserver(() => { layout(); start(); });
    const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) start(); });
    const parent = canvas.parentElement!;
    resize.observe(canvas); seen.observe(canvas); parent.addEventListener("pointermove", move);
    document.fonts.ready.then(start);
    return () => { cancelAnimationFrame(frame); resize.disconnect(); seen.disconnect(); parent.removeEventListener("pointermove", move); };
  }, [texts]);
  return <canvas ref={ref} className="lens" aria-hidden />;
}
