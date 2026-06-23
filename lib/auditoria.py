"""
lib/auditoria.py — Sistema de auditoria e geração de relatórios do Orbis Deploy.

Fornece:
- Classe ``Auditoria``: log thread-safe por processo, com handle persistente
  (1 FD por instância) e suporte a gerenciador de contexto (``with``).
- Função ``registrar_auditoria_painel``: log de ações da UI com RotatingFileHandler.
"""
import threading
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from pathlib import Path
from config import PASTA_LOGS
from lib.relatorio import gerar_relatorio_csv
from rich.console import Console

console = Console()

# ---------------------------------------------------------------------------
# Logger de auditoria do painel com rotação automática
# ---------------------------------------------------------------------------
_painel_logger: logging.Logger | None = None
_painel_logger_lock = threading.Lock()


def _get_painel_logger() -> logging.Logger:
    """
    Retorna (criando na primeira chamada) o logger de auditoria do painel
    com RotatingFileHandler — 10 MB por arquivo, últimos 5 backups mantidos.
    Thread-safe via double-checked locking.
    """
    global _painel_logger
    if _painel_logger is not None:
        return _painel_logger
    with _painel_logger_lock:
        if _painel_logger is not None:
            return _painel_logger
        PASTA_LOGS.mkdir(parents=True, exist_ok=True)
        arquivo = PASTA_LOGS / "auditoria_painel.log"
        handler = RotatingFileHandler(
            arquivo,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger = logging.getLogger("orbis.auditoria_painel")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        logger.propagate = False
        _painel_logger = logger
    return _painel_logger



class Auditoria:
    """
    Classe responsável por centralizar os logs de auditoria e geração
    de relatórios consolidados em conformidade com as regras do hospital.
    """

    def __init__(self, nome_processo: str):
        self.nome_processo = nome_processo
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.arquivo_log = PASTA_LOGS / f"{nome_processo}_{self.timestamp}.log"
        self.lock = threading.Lock()

        # Armazenamento em memória para exportação posterior
        self.registros_resumo = []
        self.registros_detalhados = []

        # Garante a existência do diretório de logs
        PASTA_LOGS.mkdir(parents=True, exist_ok=True)

        # CORREÇÃO: Mantém o handle aberto durante toda a vida da instância.
        # Antes: open()/close() a cada registrar_acao() → OSError (Too many open files).
        # Agora: 1 open por instância, fechado em salvar_relatorios() ou __del__.
        self._log_handle = open(self.arquivo_log, "a", encoding="utf-8")

    def registrar_acao(
        self,
        computador: str,
        acao: str,
        resultado: str,
        mensagem: str
    ) -> None:
        """
        Registra uma ação realizada em um computador no arquivo de log
        e exibe no terminal com formatação rica.
        """
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Gravação thread-safe usando o handle persistente (sem open/close por chamada)
        linha = f"{agora}\n{computador}\n{acao}\n{resultado}\n{mensagem}\n\n"
        with self.lock:
            self._log_handle.write(linha)
            self._log_handle.flush()

        # Exibição no terminal via rich
        estilo = "green" if resultado == "OK" else "yellow" if resultado == "OFFLINE" else "red"
        console.print(
            f"[dim]{agora}[/] | [bold]{computador:<15}[/] | [cyan]{acao:<20}[/] | "
            f"[{estilo}]{resultado:<8}[/] | {mensagem}"
        )

    def adicionar_resumo(
        self,
        computador: str,
        status: str,
        itens_removidos: int = 0,
        itens_nao_encontrados: int = 0
    ) -> None:
        """Adiciona uma linha ao relatório de resumo (thread-safe)."""
        with self.lock:
            self.registros_resumo.append([
                computador,
                status,
                itens_removidos,
                itens_nao_encontrados
            ])

    def adicionar_detalhe(
        self,
        computador: str,
        objeto: str,
        tipo: str,
        resultado: str
    ) -> None:
        """Adiciona uma linha ao relatório detalhado (thread-safe)."""
        with self.lock:
            self.registros_detalhados.append([
                computador,
                objeto,
                tipo,
                resultado
            ])


    def salvar_relatorios(self) -> tuple[Path, Path]:
        """
        Exporta as tabelas acumuladas para arquivos CSV resumo e detalhado
        e fecha o handle do arquivo de log.

        Returns:
            tuple[Path, Path]: Caminhos para o arquivo resumo e detalhado gerados.
        """
        # Fecha o handle persistente do log ao finalizar o ciclo de vida da instância
        self._fechar_log()

        cabecalho_resumo = [
            "Computador",
            "Status",
            "Itens_Removidos",
            "Itens_Nao_Encontrados"
        ]
        cabecalho_detalhado = [
            "Computador",
            "Objeto",
            "Tipo",
            "Resultado"
        ]

        arq_resumo = gerar_relatorio_csv(
            self.registros_resumo,
            "resumo",
            self.nome_processo,
            self.timestamp,
            cabecalho_resumo
        )

        arq_detalhado = gerar_relatorio_csv(
            self.registros_detalhados,
            "detalhado",
            self.nome_processo,
            self.timestamp,
            cabecalho_detalhado
        )

        return arq_resumo, arq_detalhado

    def _fechar_log(self) -> None:
        """Fecha o handle do arquivo de log de forma segura e idempotente."""
        with self.lock:
            if hasattr(self, "_log_handle") and not self._log_handle.closed:
                try:
                    self._log_handle.close()
                except Exception:
                    pass

    def __enter__(self) -> "Auditoria":
        """Habilita uso com bloco 'with', garantindo fechamento automático."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        """Fecha o handle de log ao sair do bloco 'with'. Não suprime exceções."""
        self._fechar_log()
        return False

    def __del__(self) -> None:
        """Garante fechamento do handle mesmo se salvar_relatorios() nunca for chamado."""
        self._fechar_log()


def registrar_auditoria_painel(operador: str, acao: str, detalhe: str) -> None:
    """
    Registra uma ação executada no painel web em logs/auditoria_painel.log.
    Usa RotatingFileHandler: 10 MB por arquivo, 5 backups — sem crescimento infinito.
    O logging.Handler é thread-safe internamente; lock manual removido.
    """
    try:
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"[{agora}] Operador: {operador} | Ação: {acao} | Detalhe: {detalhe}"
        _get_painel_logger().info(linha)
    except Exception:
        pass