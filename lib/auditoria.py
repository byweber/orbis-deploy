import os
import threading
from datetime import datetime
from pathlib import Path
from config import PASTA_LOGS
from lib.relatorio import gerar_relatorio_csv
from rich.console import Console

console = Console()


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

        # Gravação em arquivo texto protegida por lock para evitar concorrência e vazamento de FD
        with self.lock:
            with open(self.arquivo_log, "a", encoding="utf-8") as f:
                f.write(f"{agora}\n")
                f.write(f"{computador}\n")
                f.write(f"{acao}\n")
                f.write(f"{resultado}\n")
                f.write(f"{mensagem}\n")
                f.write("\n")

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
        Exporta as tabelas acumuladas para arquivos CSV resumo e detalhado.

        Returns:
            tuple[Path, Path]: Caminhos para o arquivo resumo e detalhado gerados.
        """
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


PAINEL_LOG_LOCK = threading.Lock()

def registrar_auditoria_painel(operador: str, acao: str, detalhe: str) -> None:
    """
    Registra uma ação executada no painel web pelo operador em logs/auditoria_painel.log.
    """
    try:
        PASTA_LOGS.mkdir(parents=True, exist_ok=True)
        arquivo = PASTA_LOGS / "auditoria_painel.log"
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with PAINEL_LOG_LOCK:
            with open(arquivo, "a", encoding="utf-8") as f:
                f.write(f"[{agora}] Operador: {operador} | Ação: {acao} | Detalhe: {detalhe}\n")
    except Exception:
        pass