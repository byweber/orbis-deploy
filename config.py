"""
config.py — Configurações centralizadas do Orbis Deploy.

Todas as constantes de infraestrutura, caminhos, limites de concorrência e
parâmetros de protocolo (SMB, WinRM) são definidos aqui. Altere este arquivo
para adaptar o sistema ao ambiente sem modificar código de negócio.
"""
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
# SERVIDORES
# ============================================================

# Servidor de origem dos pacotes de instalação (CentBrowser, SoulMV, etc.)
# Centralizado aqui para evitar hardcoding espalhado pelo código.
SERVIDOR_APLICATIVOS = "hsj5010dw"

# ============================================================
# EXECUÇÃO
# ============================================================

MAX_THREADS = 30

TIMEOUT_PING = 1

SMB_PROTOCOLO = "SMB3"

# ============================================================
# WINRM
# ============================================================

# Para habilitar HTTPS: configure o certificado WinRM nas estações via GPO e
# ajuste WINRM_SSL = True e WINRM_PORT = 5986. Nenhuma outra alteração
# de código é necessária — lib/winrm.py propaga automaticamente.
WINRM_SSL = False       # False = HTTP/5985  |  True = HTTPS/5986
WINRM_PORT = 5985       # 5985 = HTTP        |  5986 = HTTPS
WINRM_TIMEOUT = 5       # Timeout de conexão WinRM em segundos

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


def carregar_itens_limpeza() -> list:
    """
    Carrega dinamicamente os itens de limpeza do arquivo limpeza.txt a cada chamada.
    Usar esta função (em vez da constante ITENS_LIMPEZA) garante que alterações
    feitas pela UI sejam refletidas na próxima execução sem reiniciar o servidor.
    """
    return _carregar_lista_limpeza(BASE_DIR / "limpeza.txt")


# Mantido por compatibilidade retroativa com imports existentes.
# ATENÇÃO: Este valor é estático (carregado no boot do módulo).
# Prefira chamar carregar_itens_limpeza() diretamente em rotinas de execução.
ITENS_LIMPEZA = carregar_itens_limpeza()

# ============================================================
# DEPLOY
# ============================================================

EXTENSOES_ATALHOS = (
    ".url",
    ".lnk"
)

# ============================================================
# CARREGAMENTO DE COMPUTADORES
# ============================================================

def carregar_computadores() -> list[str]:
    """
    Carrega a lista de computadores a partir do arquivo configurado,
    removendo comentários e linhas vazias.
    """
    caminho = BASE_DIR / ARQUIVO_COMPUTADORES
    if not caminho.exists():
        return []
    with open(caminho, "r", encoding="utf-8") as f:
        return [
            linha.strip()
            for linha in f
            if linha.strip() and not linha.strip().startswith("#")
        ]