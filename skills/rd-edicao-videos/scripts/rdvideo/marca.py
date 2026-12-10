"""Constantes da marca e do guia de edição da RD Station.

Fonte: guia-edicao-de-videos-RD-Station (references/guia-edicao-videos.md).
Cada constante cita a seção do guia. Se o guia mudar, atualize aqui e em
references/; o QA usa estes valores como regra.
"""

# Seção 01 · Formatos
FORMATOS = {
    "horizontal": {"w": 1920, "h": 1080, "canais": ["youtube", "linkedin"]},
    "vertical": {"w": 1080, "h": 1920, "canais": ["instagram", "tiktok", "shorts", "linkedin"]},
}
FPS_SAIDA = 30

# Seção 01 · Cores (HEX). Laranja é proibido (seção 05).
CORES = {
    "ciano": "#00DBFF",
    "azul_marinho": "#002233",
    "roxo": "#A44DFF",
    "verde_limao": "#D9FF65",
    "verde_agua": "#00FFD4",
    "pink": "#FF009E",
    "branco": "#FFFFFF",
}

# Seção 01 · Fontes
FONTE_PRINCIPAL = "TOTVS"
FONTE_LEGENDA = "TOTVS ExtraBold"          # legendas verticais
FONTE_DESTAQUE_VERTICAL = "DM Serif Display"  # destaques em verticais
FONTES_SEM_REGRA = ["DM Sans", "Volling"]  # não sugerir como padrão

# Seção 03 · Padrão da legenda vertical
LEGENDA = {
    "max_caracteres": 12,
    "min_duracao_s": 1.4,
    "y_base": 1200,          # em 1080x1920, logo abaixo do centro
    "x_centro": 540,
    "entrada_s": 0.13,       # 0 -> 100% opacidade
    "entrada_desce_px": 30,
    "cor": "#FFFFFF",
    "cor_destaque": "#00DBFF",
}

# Posição da legenda (linha de base, 1080x1920). "padrao" = guia (logo abaixo do centro, dentro
# da área segura). "inferior" = pedido do cliente: abaixo da área segura (y1=1211), sobre as
# pernas; fica acima da descrição do TikTok/Reels na maioria dos aparelhos, mas o QA sinaliza.
LEGENDA_POSICOES = {"padrao": 1200, "inferior": 1480}

# Seção 03 · Área segura (1080x1920)
AREA_SEGURA = {"x0": 121, "x1": 840, "y0": 253, "y1": 1211,
               "faixa_topo_y1": 360, "faixa_topo_x1": 958}

# Seção 05 · Nomes de produto (regex -> nome correto)
NOMES_PRODUTO = [
    (r"\bRD\s*Station\s*Marketing\b", "RD Marketing"),
    (r"\bRDSM\b", "RD Marketing"),
    (r"\bRD\s*Station\s*CRM\b", "RD Vendas"),
    (r"\bRD\s*CRM\b", "RD Vendas"),
    (r"\bRDCRM\b", "RD Vendas"),
    (r"\bRD\s*Station\s*Conversas\b", "RD Atendimento"),
    (r"\bRD\s*Conversas\b", "RD Atendimento"),
    (r"\bRDSC\b", "RD Atendimento"),
    # "Conversas" como nome de produto (ex.: "no Conversas você...") – só sinaliza
    (r"\b(no|do|pelo|o)\s+Conversas\b", "RD Atendimento"),
]

# Tour do guia (09/12/2026): a marca caminha para "RD Station" unificado. Quando a
# especificidade não for necessária, prefira "RD Station" a nomes de produto.
PREFERIR_RD_STATION_UNIFICADO = True
NOMES_ATUAIS = ["RD Marketing", "RD Vendas", "RD Atendimento"]

# Prioridade de cores (tour do guia): azuis principais > roxo (destaque de texto em
# verticais) > verde-limão, verde-água e pink só em detalhes.
PRIORIDADE_CORES = ["ciano", "azul_marinho", "roxo", "verde_limao", "verde_agua", "pink"]

# Seção 04 · Áudio
LUFS_ALVO = -14.0        # referência de mercado para redes; o guia não fixa número
TRUE_PEAK_MAX = -1.0

# Seção 05 · Ritmo: limite para "trecho longo estático"
ESTATICO_MAX_S = {"horizontal": 8.0, "vertical": 4.0}

# Seções do guia, para citar nos apontamentos
SECOES = {
    "formatos": "Seção 01 · Formatos",
    "cores": "Seção 01 · Cores",
    "fontes": "Seção 01 · Fontes",
    "yt_assinaturas": "Seção 02 · Assinaturas",
    "yt_mogrts": "Seção 02 · MOGRTs e textos na tela",
    "yt_transicoes": "Seção 02 · Transições",
    "yt_cor": "Seção 02 · Cor da imagem",
    "yt_telas": "Seção 02 · Telas de produtos",
    "yt_legendas": "Seção 02 · Legendas",
    "v_ritmo": "Seção 03 · Cortes e ritmo",
    "v_recursos": "Seção 03 · Recursos visuais",
    "v_legenda": "Seção 03 · Copy e legenda",
    "v_assinatura": "Seção 03 · Assinatura de marca",
    "v_area": "Seção 03 · Área segura",
    "v_gancho": "Seção 03 · Referências criativas (gancho)",
    "som": "Seção 04 · Biblioteca de sons",
    "nao_laranja": "Seção 05 · Cor laranja",
    "nao_ritmo": "Seção 05 · Edição, motion e ritmo",
    "nao_audio": "Seção 05 · Áudio",
    "nao_produtos": "Seção 05 · Nomes e telas de produtos isoladas",
}


def hex_para_ass(hex_cor: str, alpha: int = 0) -> str:
    """#RRGGBB -> &HAABBGGRR (formato de cor do ASS/libass)."""
    h = hex_cor.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def eh_laranja(hex_cor: str) -> bool:
    """Detecta tons de laranja (matiz ~15°–45°, saturação e brilho altos)."""
    import colorsys
    h = hex_cor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    graus = hue * 360
    return 15 <= graus <= 45 and sat > 0.5 and 0.3 < light < 0.8
