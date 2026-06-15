import sys
from pathlib import Path
from lib.rede import ping
from lib.smb import executar_smb, conectar_pysmb
from lib.credenciais import obter_credenciais
from config import DOMINIO

def main():
    if len(sys.argv) < 2:
        print("Uso: .venv/bin/python diagnostico_atalho.py <HOST_OU_IP>")
        sys.exit(1)
        
    computador = sys.argv[1]
    
    # Valida conectividade
    if not ping(computador):
        print(f"Erro: O host {computador} não respondeu ao ping/conexão básica de rede.")
        sys.exit(1)
        
    usuario, senha = obter_credenciais()
    
    print(f"\n=== INICIANDO DIAGNÓSTICO DE IMPLANTAÇÃO: {computador} ===")
    
    # Localiza o atalho de teste
    atalhos = list(Path("atalhos").glob("*"))
    if not atalhos:
        print("Erro: Nenhum atalho localizado na pasta local 'atalhos/'.")
        sys.exit(1)
        
    atalho_teste = atalhos[0]
    nome_atalho = atalho_teste.name
    print(f"Atalho de teste a ser utilizado: {nome_atalho}")
    
    caminho_remoto = f"Users/Public/Desktop/{nome_atalho}"
    caminho_remoto_win = caminho_remoto.replace("/", "\\")
    
    # Passo 1: Executar a cópia
    print("\n[Passo 1] Enviando arquivo via smbclient...")
    comando_put = f'put "{atalho_teste}" "{caminho_remoto_win}"'
    res = executar_smb(computador, comando_put, usuario, senha, DOMINIO)
    print(f"  -> smbclient returncode: {res.returncode}")
    print(f"  -> stdout: {res.stdout.strip() if res.stdout else 'Vazio'}")
    print(f"  -> stderr: {res.stderr.strip() if res.stderr else 'Vazio'}")
    
    # Passo 2: Validar se está fisicamente no disco via smbclient
    print("\n[Passo 2] Verificando se o arquivo consta na listagem física via smbclient...")
    comando_dir = f'dir "Users\\Public\\Desktop\\{nome_atalho}"'
    res_dir = executar_smb(computador, comando_dir, usuario, senha, DOMINIO)
    print(f"  -> smbclient returncode: {res_dir.returncode}")
    if res_dir.returncode == 0:
        print(f"  -> O arquivo CONSTA fisicamente no diretório remoto!")
        print(f"  -> Detalhes da pasta:\n{res_dir.stdout.strip()}")
    else:
        print(f"  -> O arquivo NÃO CONSTA no diretório remoto via smbclient.")
        print(f"  -> stderr: {res_dir.stderr.strip()}")
        
    # Passo 3: Validar existência via pysmb API
    print("\n[Passo 3] Verificando existência via API pysmb...")
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, DOMINIO)
        attrs = conn.getAttributes("C$", caminho_remoto)
        print(f"  -> Sucesso! A API do Windows confirmou a existência física do arquivo.")
        print(f"  -> Tamanho no disco remoto: {attrs.file_size} bytes")
    except Exception as e:
        print(f"  -> A API pysmb relatou erro/ausência: {e}")
    finally:
        if conn:
            conn.close()
            
    print("\n=== FIM DO DIAGNÓSTICO ===")
    print("Se o arquivo foi gravado de fato (Passo 2 e 3 OK), mas não aparece na tela da máquina:")
    print("1. O usuário logado pode estar sob política de Redirecionamento de Pastas (Folder Redirection GPO), onde a Área de Trabalho dele é mapeada em um servidor de rede e não no disco local.")
    print("2. O Antivírus/EDR da estação pode ter removido o arquivo logo após a cópia.")
    print("3. O Windows Explorer apenas necessita de atualização manual (clique no Desktop + F5).")

if __name__ == "__main__":
    main()
