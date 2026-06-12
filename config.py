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
# LIMPEZA
# ============================================================

ARQUIVOS_LIMPEZA = [

    "Users/Public/Desktop/SoulMV PEP.lnk",
    "Users/Public/Desktop/SoulMV.lnk",
    "Users/Public/Desktop/SPX Imagem.url",
    "Users/Public/Desktop/CIENTIFICA LAB.url",
    "Users/Public/Desktop/FORMULARIO LIMPEZA.url",
    "Users/Public/Desktop/SOLICITACAO DE TRANSPORTE.lnk",
    "Users/Public/Desktop/MV Soul TREINAMENTO.lnk",
    "Users/Public/Desktop/SoulMV PEP - TREINAMENTO.lnk",
    "Users/Public/Desktop/SoulMV SACR - TREINAMENTO.lnk",
    "Users/Public/Desktop/REDE.bat",
    "Users/Public/Desktop/exemplo.bat",
    "Users/Public/Desktop/Spark.lnk",
    "Users/Public/Desktop/NOTIFICACAO DE EVENTOS ADVERSOS.lnk",
    "Users/Public/Desktop/FORMULARIOS VIRADA DO SISTEMA.lnk",
    "Users/Public/Desktop/MODELO_AIH.pdf",
    "Windows/System32/INSTALACAO IMPRESSORAS.lnk"

]

PASTAS_LIMPEZA = [

    "weasis-portable",
    "Users/Public/Desktop/MV2000",
    "BMA",
    "instalacao_mv2000",
    "JAMS Informatica",
    "orant",
    "Recursos",
    "UTIL"

]

# ============================================================
# DEPLOY
# ============================================================

EXTENSOES_ATALHOS = (
    ".url",
    ".lnk"
)