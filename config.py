from pathlib import Path

# ============================================================
# PROJETO
# ============================================================

PROJETO = "Orbis Deploy"
VERSAO = "1.0"

# ============================================================
# DOMÍNIO
# ============================================================

DOMINIO = "PMJLLE"

# ============================================================
# EXECUÇÃO
# ============================================================

MAX_THREADS = 50

TIMEOUT_PING = 1

SMB_PROTOCOLO = "SMB3"

# ============================================================
# ARQUIVOS
# ============================================================

ARQUIVO_COMPUTADORES = "computadores.txt"

# ============================================================
# DIRETÓRIOS
# ============================================================

BASE_DIR = Path(__file__).parent

PASTA_ATALHOS = BASE_DIR / "atalhos"
PASTA_RELATORIOS = BASE_DIR / "relatorios"
PASTA_LOGS = BASE_DIR / "logs"

for pasta in [
    PASTA_ATALHOS,
    PASTA_RELATORIOS,
    PASTA_LOGS
]:
    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

# ============================================================
# LIMPEZA (Carregamento Dinâmico de Arquivos de Configuração)
# ============================================================

def _carregar_lista_limpeza(caminho_arquivo: Path) -> list:
    """
    Carrega itens de um arquivo de configuração de texto,
    ignorando comentários e linhas vazias.
    """
    if not caminho_arquivo.exists():
        caminho_arquivo.write_text("# Adicione um caminho por linha\n", encoding="utf-8")
        return []
    with open(caminho_arquivo, "r", encoding="utf-8") as f:
        return [
            linha.strip()
            for linha in f
            if linha.strip() and not linha.strip().startswith("#")
        ]


ARQUIVOS_LIMPEZA = _carregar_lista_limpeza(BASE_DIR / "arquivos_limpeza.txt")
PASTAS_LIMPEZA = _carregar_lista_limpeza(BASE_DIR / "pastas_limpeza.txt")

# ============================================================
# DEPLOY
# ============================================================

EXTENSOES_ATALHOS = (
    ".url",
    ".lnk"
)