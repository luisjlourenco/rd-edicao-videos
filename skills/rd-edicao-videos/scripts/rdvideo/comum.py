"""Utilitários: ffmpeg/ffprobe, tempo, caminhos e catálogo de assets."""
import json
import os
import subprocess
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2]
REFS = SKILL_DIR / "references"


def run(cmd, quiet=True, **kw):
    cmd = [str(c) for c in cmd]
    if cmd[0] == "ffmpeg" and quiet:
        cmd[1:1] = ["-hide_banner", "-loglevel", "error", "-y"]
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Falhou: {' '.join(cmd)[:400]}\n{r.stderr[-2000:]}")
    return r


def ffprobe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
             "-show_streams", path])
    return json.loads(r.stdout)


def info_midia(path):
    """Largura/altura já considerando rotação, fps, duração e presença de áudio."""
    d = ffprobe(path)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    dur = float(d["format"].get("duration", 0) or 0)
    out = {"duracao": dur, "tem_audio": a is not None, "tem_video": v is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
        rot = int(v.get("tags", {}).get("rotate", rot) or rot)
        if abs(rot) % 180 == 90:
            w, h = h, w
        num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1").split("/")
        fps = float(num) / float(den) if float(den) else 30.0
        out.update({"largura": w, "altura": h, "rotacao": rot, "fps": round(fps, 3),
                    "codec_video": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
                    "cor": {k: v.get(k) for k in ("color_primaries", "color_transfer", "color_space", "color_range")
                            if v.get(k) and v.get(k) != "unknown"}})
        out["orientacao"] = "vertical" if h > w else ("quadrado" if h == w else "horizontal")
    return out


def mmss(seg: float) -> str:
    seg = max(0.0, seg)
    m, s = divmod(seg, 60)
    return f"{int(m):02d}:{s:05.2f}" if s % 1 else f"{int(m):02d}:{int(s):02d}"


def mmss_curto(seg: float) -> str:
    m, s = divmod(int(round(max(0.0, seg))), 60)
    return f"{m:02d}:{s:02d}"


def carregar_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def salvar_json(obj, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- assets
def assets_dir() -> Path:
    return Path(os.environ.get("RD_ASSETS_DIR",
                               Path.home() / ".cache" / "rd-edicao-videos" / "assets"))


def catalogo():
    cat = carregar_json(REFS / "assets-runtime.json")
    plano = {}
    for grupo, itens in cat.items():
        if grupo.startswith("_"):
            continue
        for chave, item in itens.items():
            plano[chave] = dict(item, grupo=grupo, chave=chave)
    return plano


def caminho_asset(chave):
    """Retorna o caminho local do asset (ou None se ainda não foi baixado)."""
    cat = catalogo()
    if chave not in cat:
        raise KeyError(f"Asset desconhecido: {chave}. Veja references/assets-runtime.json")
    item = cat[chave]
    p = assets_dir() / item["subpasta"] / item["arquivo"]
    if p.exists():
        return p
    achados = list(assets_dir().rglob(item["arquivo"]))
    return achados[0] if achados else None


def dir_fontes() -> Path:
    """Extrai os zips de fonte (se preciso) e devolve a pasta com os .ttf."""
    base = assets_dir() / "fonts"
    destino = base / "_ttf"
    destino.mkdir(parents=True, exist_ok=True)
    for z in base.glob("*.zip"):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if n.lower().endswith((".ttf", ".otf")) and not Path(n).name.startswith("."):
                    alvo = destino / Path(n).name
                    if not alvo.exists():
                        alvo.write_bytes(zf.read(n))
    for f in base.rglob("*.ttf"):
        if f.parent != destino and not (destino / f.name).exists():
            (destino / f.name).write_bytes(f.read_bytes())
    return destino


def fonte_ttf(nome_arquivo):
    p = dir_fontes() / nome_arquivo
    return p if p.exists() else None


def status_assets():
    """Lista o que já está no cache e o que falta baixar (com ID do Drive)."""
    linhas = []
    for chave, item in catalogo().items():
        p = caminho_asset(chave)
        linhas.append({
            "chave": chave, "grupo": item["grupo"], "arquivo": item["arquivo"],
            "id_drive": item["id"], "subpasta": item["subpasta"],
            "presente": bool(p), "excede_10mb": item.get("excede_10mb", False),
        })
    return linhas
