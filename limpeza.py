import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    ARQUIVO_COMPUTADORES,
    ARQUIVOS_LIMPEZA,
    PASTAS_LIMPEZA
)
from lib.rede import ping
from lib.smb import existe, remover_arquivo, remover_diretorio_recursivo, limpar_temporarios_usuarios
from lib.credenciais import obter_credenciais
from lib.auditoria import Auditoria


def limpar_computador(
    computador: str,
    usuario: str,
    senha: str,
    auditor: Auditoria
) -> dict:
    """
    Executa o procedimento de limpeza de arquivos obsoletos e pastas em uma estação.
    Retorna o dicionário de status padrão do projeto.
    """
    computador = computador.strip()

    if not ping(computador):
        auditor.registrar_acao(
            computador,
            acao="PING",
            resultado="OFFLINE",
            mensagem="Estação inalcançável via ping"
        )
        for arq in ARQUIVOS_LIMPEZA:
            auditor.adicionar_detalhe(
                computador,
                objeto=arq,
                tipo="ARQUIVO",
                resultado="OFFLINE"
            )
        for pasta in PASTAS_LIMPEZA:
            auditor.adicionar_detalhe(
                computador,
                objeto=pasta,
                tipo="PASTA",
                resultado="OFFLINE"
            )
        auditor.adicionar_resumo(
            computador,
            status="OFFLINE",
            itens_removidos=0,
            itens_nao_encontrados=0
        )
        return {
            "computador": computador,
            "status": "OFFLINE",
            "mensagem": "Estação offline ou inalcançável"
        }

    auditor.registrar_acao(
        computador,
        acao="PING",
        resultado="OK",
        mensagem="Estação respondeu ao ping"
    )

    itens_removidos = 0
    itens_nao_encontrados = 0
    erros = []

    # Limpeza de Arquivos
    for arq in ARQUIVOS_LIMPEZA:
        try:
            if existe(computador, arq, usuario, senha, DOMINIO):
                sucesso = remover_arquivo(computador, arq, usuario, senha, DOMINIO)
                if sucesso:
                    itens_removidos += 1
                    auditor.registrar_acao(
                        computador,
                        acao="REMOVER_ARQUIVO",
                        resultado="OK",
                        mensagem=f"Arquivo '{arq}' removido com sucesso"
                    )
                    auditor.adicionar_detalhe(
                        computador,
                        objeto=arq,
                        tipo="ARQUIVO",
                        resultado="REMOVIDO"
                    )
                else:
                    raise Exception("Falha na exclusão do arquivo")
            else:
                itens_nao_encontrados += 1
                auditor.registrar_acao(
                    computador,
                    acao="VERIFICAR_ARQUIVO",
                    resultado="OK",
                    mensagem=f"Arquivo '{arq}' não existe"
                )
                auditor.adicionar_detalhe(
                    computador,
                    objeto=arq,
                    tipo="ARQUIVO",
                    resultado="NAO_ENCONTRADO"
                )
        except Exception as e:
            msg_erro = str(e).strip()
            erros.append(f"Arquivo {arq}: {msg_erro}")
            auditor.registrar_acao(
                computador,
                acao="REMOVER_ARQUIVO",
                resultado="ERRO",
                mensagem=f"Falha ao remover arquivo '{arq}': {msg_erro}"
            )
            auditor.adicionar_detalhe(
                computador,
                objeto=arq,
                tipo="ARQUIVO",
                resultado=f"FALHA: {msg_erro}"
            )

    # Limpeza de Pastas
    for pasta in PASTAS_LIMPEZA:
        try:
            if existe(computador, pasta, usuario, senha, DOMINIO):
                sucesso = remover_diretorio_recursivo(computador, pasta, usuario, senha, DOMINIO)
                if sucesso:
                    itens_removidos += 1
                    auditor.registrar_acao(
                        computador,
                        acao="REMOVER_PASTA",
                        resultado="OK",
                        mensagem=f"Pasta '{pasta}' removida com sucesso"
                    )
                    auditor.adicionar_detalhe(
                        computador,
                        objeto=pasta,
                        tipo="PASTA",
                        resultado="REMOVIDA"
                    )
                else:
                    raise Exception("Falha na remoção da pasta")
            else:
                itens_nao_encontrados += 1
                auditor.registrar_acao(
                    computador,
                    acao="VERIFICAR_PASTA",
                    resultado="OK",
                    mensagem=f"Pasta '{pasta}' não existe"
                )
                auditor.adicionar_detalhe(
                    computador,
                    objeto=pasta,
                    tipo="PASTA",
                    resultado="NAO_ENCONTRADA"
                )
        except Exception as e:
            msg_erro = str(e).strip()
            erros.append(f"Pasta {pasta}: {msg_erro}")
            auditor.registrar_acao(
                computador,
                acao="REMOVER_PASTA",
                resultado="ERRO",
                mensagem=f"Falha ao remover pasta '{pasta}': {msg_erro}"
            )
            auditor.adicionar_detalhe(
                computador,
                objeto=pasta,
                tipo="PASTA",
                resultado=f"FALHA: {msg_erro}"
            )

    # Limpeza de pastas temporárias de perfis de usuários
    try:
        removidos_temp, erros_temp = limpar_temporarios_usuarios(computador, usuario, senha, DOMINIO)
        itens_removidos += removidos_temp
        if removidos_temp > 0:
            auditor.registrar_acao(
                computador,
                acao="LIMPAR_TEMPORARIOS",
                resultado="OK",
                mensagem=f"Limpos {removidos_temp} arquivos temporários de perfis de usuários (erros/bloqueados: {erros_temp})"
            )
            auditor.adicionar_detalhe(
                computador,
                objeto="Perfis de Usuários (Temp)",
                tipo="TEMPORARIOS",
                resultado=f"LIMPO ({removidos_temp} itens removidos)"
            )
    except Exception as e:
        auditor.registrar_acao(
            computador,
            acao="LIMPAR_TEMPORARIOS",
            resultado="AVISO",
            mensagem=f"Não foi possível limpar os temporários dos usuários: {e}"
        )

    if erros:
        status_final = "ERRO"
        mensagem_final = f"Erros durante a limpeza: {'; '.join(erros)}"
    else:
        status_final = "OK"
        mensagem_final = f"Limpeza concluída ({itens_removidos} removidos, {itens_nao_encontrados} não encontrados)"

    auditor.adicionar_resumo(
        computador,
        status=status_final,
        itens_removidos=itens_removidos,
        itens_nao_encontrados=itens_nao_encontrados
    )

    return {
        "computador": computador,
        "status": status_final,
        "mensagem": mensagem_final
    }


def main():
    print(f"=== {PROJETO} v{VERSAO} - LIMPEZA DE ESTAÇÕES ===")

    computadores_path = Path(ARQUIVO_COMPUTADORES)
    if not computadores_path.exists():
        print(f"Erro: Arquivo '{ARQUIVO_COMPUTADORES}' não encontrado!")
        sys.exit(1)

    with open(computadores_path, "r", encoding="utf-8") as f:
        computadores = [
            linha.strip()
            for linha in f
            if linha.strip() and not linha.strip().startswith("#")
        ]

    if not computadores:
        print("Nenhum computador encontrado na lista para limpeza!")
        sys.exit(0)

    print(f"Carregados {len(computadores)} computadores para limpeza.")

    usuario, senha = obter_credenciais()

    # Pre-flight Check: valida as credenciais no primeiro host online para evitar lockout no AD
    print("\nExecutando teste prévio de credenciais (Pre-flight Check)...")
    validado = False
    erro_autenticacao = False
    erro_detalhado = ""

    from lib.smb import validar_credenciais_smb

    for pc in computadores:
        if ping(pc):
            try:
                if validar_credenciais_smb(pc, usuario, senha, DOMINIO):
                    validado = True
                    break
                else:
                    erro_autenticacao = True
                    break
            except Exception as e:
                erro_detalhado = str(e)
                continue

    if erro_autenticacao:
        print("\n[ERRO OPERACIONAL CRÍTICO] As credenciais informadas foram RECUSADAS pelo domínio!")
        print("Execução abortada imediatamente para evitar o bloqueio (Lockout) da conta no Active Directory.")
        sys.exit(1)

    if not validado and computadores:
        print(f"\n[AVISO] Não foi possível validar as credenciais em nenhuma estação ativa.")
        if erro_detalhado:
            print(f"Último erro de rede reportado: {erro_detalhado}")
        confirmacao = input("Deseja prosseguir com a execução paralela mesmo assim? (s/N): ").strip().lower()
        if confirmacao != 's':
            print("Execução cancelada pelo operador.")
            sys.exit(0)

    print("Credenciais validadas com sucesso. Iniciando processamento paralelo...\n")

    auditor = Auditoria(nome_processo="limpeza")
    print(f"Log de execução sendo salvo em: {auditor.arquivo_log}")

    resultados = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        tarefas = {
            executor.submit(
                limpar_computador,
                pc,
                usuario,
                senha,
                auditor
            ): pc
            for pc in computadores
        }

        for tarefa in as_completed(tarefas):
            pc = tarefas[tarefa]
            try:
                res = tarefa.result()
                resultados.append(res)
            except Exception as e:
                msg_erro = f"Exceção não tratada na thread: {e}"
                auditor.registrar_acao(
                    pc,
                    acao="LIMPEZA_GERAL",
                    resultado="ERRO",
                    mensagem=msg_erro
                )
                auditor.adicionar_resumo(
                    pc,
                    status="ERRO",
                    itens_removidos=0,
                    itens_nao_encontrados=0
                )
                resultados.append({
                    "computador": pc,
                    "status": "ERRO",
                    "mensagem": msg_erro
                })

    arq_resumo, arq_detalhado = auditor.salvar_relatorios()

    print("\n=== LIMPEZA DE ESTAÇÕES CONCLUÍDA ===")
    print(f"Total de computadores processados: {len(resultados)}")
    print(f"Relatório Resumo: {arq_resumo}")
    print(f"Relatório Detalhado: {arq_detalhado}")
    print(f"Log detalhado em: {auditor.arquivo_log}")


if __name__ == "__main__":
    main()