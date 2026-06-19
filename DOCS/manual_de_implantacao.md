# Manual de Implantação e Instalação: Orbis Deploy
**Hospital Municipal São José**  
**Guia Passo a Passo para Novas Instalações**

Este documento fornece as instruções passo a passo para implantar a plataforma **Orbis Deploy** do zero em um novo servidor corporativo rodando Linux (Debian, Ubuntu ou RedHat).

---

## 1. Pré-Requisitos do Sistema

Antes de iniciar a instalação, certifique-se de que o servidor atende aos seguintes requisitos:

### A. Sistema Operacional e Rede
* **SO:** Ubuntu Server 22.04 LTS (ou superior) ou RHEL 9 (ou superior).
* **Conectividade:** O servidor Linux deve possuir rota e acesso livre às portas:
  * **TCP 445 (SMB):** Para transferência de atalhos e instaladores.
  * **TCP 5985 (WinRM HTTP):** Para execução remota de scripts administrativos.
  * **ICMP (Ping):** Para diagnóstico rápido de disponibilidade física.
  * **UDP/TCP 53 (DNS):** Acesso aos resolvedores DNS do domínio corporativo.

### B. Dependências do Sistema Linux
Instale os pacotes básicos executando:

```bash
# Para sistemas Debian/Ubuntu:
sudo apt update
sudo apt install -y python3 python3-pip python3-venv smbclient iputils-ping git

# Para sistemas RedHat/CentOS/RHEL:
sudo dyl install -y python3 python3-pip samba-client iputils git
```

---

## 2. Preparação do Diretório e Clonagem

1. Crie o diretório base do projeto e ajuste as permissões de usuário:
   ```bash
   mkdir -p /home/lucas/orbis-deploy
   cd /home/lucas/orbis-deploy
   ```

2. Crie a estrutura de diretórios necessária para a operação:
   ```bash
   mkdir -p atalhos relatorios logs aplicativos
   ```

---

## 3. Configuração do Ambiente Virtual (Virtualenv)

É fundamental utilizar um ambiente virtual isolado para evitar conflito com as bibliotecas do sistema operacional.

1. Crie o ambiente virtual Python:
   ```bash
   python3 -m venv .venv
   ```

2. Ative o ambiente virtual:
   ```bash
   source .venv/bin/activate
   ```

3. Crie o arquivo `requirements.txt` com as seguintes dependências:
   ```text
   pypsrp>=0.8.0
   pysmb>=1.2.9
   python-dotenv>=1.0.0
   streamlit>=1.35.0
   pandas>=2.0.0
   rich>=13.0.0
   cryptography>=41.0.0
   ```

4. Instale as dependências:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

## 4. Integração dos Instaladores de Aplicativos

Para viabilizar a rotina de instalação remota (ex: CentBrowser / SoulMV):

1. Obtenha a pasta de instaladores e scripts homologados (`CENTBrowser2_1_7/`) e insira no servidor (ex: em `/home/lucas/Documentos/CENTBrowser2_1_7`).
2. Crie um link simbólico apontando para a pasta interna do projeto para que a console web consiga ler os binários sem duplicar arquivos em disco:
   ```bash
   ln -s /home/lucas/Documentos/CENTBrowser2_1_7 /home/lucas/orbis-deploy/aplicativos/CENTBrowser2_1_7
   ```

---

## 5. Configuração de Segurança de Acesso

1. Crie o arquivo `.env` na raiz do projeto contendo as variáveis padrão do AD caso queira utilizar execução síncrona agendada (Cron/Term):
   ```env
   ORBIS_USER=operador_ad
   ORBIS_PASSWORD=senha_segura
   ```

2. Restrinja rigorosamente as permissões de acesso ao arquivo `.env` para que somente o usuário dono do processo consiga ler as credenciais:
   ```bash
   chmod 600 /home/lucas/orbis-deploy/.env
   ```

---

## 6. Criação de Serviço do Streamlit (Systemd)

Para que a console gráfica web do **Orbis Deploy** permaneça online permanentemente, inicie automaticamente com o boot do servidor e recupere-se de falhas, configure um serviço Systemd.

1. Crie o arquivo do serviço com privilégios de superusuário:
   ```bash
   sudo nano /etc/systemd/system/orbis-deploy.service
   ```

2. Insira a configuração abaixo (ajuste o usuário e caminhos se necessário):
   ```ini
   [Unit]
   Description=Console Web Orbis Deploy
   After=network.target

   [Service]
   Type=simple
   User=lucas
   WorkingDirectory=/home/lucas/orbis-deploy
   ExecStart=/home/lucas/orbis-deploy/.venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
   Restart=always
   RestartSec=5
   Environment=PYTHONUNBUFFERED=1

   [Install]
   WantedBy=multi-user.target
   ```

3. Recarregue os daemons, habilite o serviço para iniciar no boot e inicie o painel:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable orbis-deploy.service
   sudo systemctl start orbis-deploy.service
   ```

4. Verifique o status da aplicação:
   ```bash
   sudo systemctl status orbis-deploy.service
   ```

---

## 7. Preparação das Estações Alvo (Active Directory GPO)

As estações Windows de destino precisam estar adequadas para aceitar as requisições de deploy e suporte. Distribua as seguintes regras via GPO no domínio corporativo:

1. **Firewall do Windows (Entrada):**
   * Liberar porta **TCP 445 (SMB)** para a faixa de IPs do servidor de automação.
   * Liberar porta **TCP 5985 (WinRM HTTP)** para a faixa de IPs do servidor.
2. **WinRM QuickConfig (PowerShell):**
   Execute em cada máquina ou configure no script de startup de GPO:
   ```powershell
   Enable-PSRemoting -Force -SkipNetworkProfileCheck
   Set-Service WinRM -StartupType Automatic
   Start-Service WinRM
   ```

---

## 8. Checklist de Validação Pós-Implantação

Realize os seguintes testes rápidos para validar a conformidade da instalação:

* [ ] **Acesso Web:** Abra o navegador na rede e acesse `http://<IP_DO_SERVIDOR>:8501`. A tela de login institucional deve carregar perfeitamente.
* [ ] **Validação de Login AD:** Insira um login de teste que comece com a letra **'a'** e verifique se o login é efetuado após a verificação em uma máquina online.
* [ ] **Cofre de Sessão:** Verifique se, após o logout voluntário, as credenciais são removidas de `st.session_state` e o arquivo `logs/auditoria_painel.log` registrou o evento de logout corretamente.
* [ ] **Instalação do CentBrowser:** Teste a instalação remota ou limpeza do spooler em uma máquina de laboratório na aba *Ferramentas de Suporte* e verifique se os processos são afetados e relatados com sucesso na tela.

---

## 9. Customização para Outros Usuários (ex: root)

Caso a instalação seja realizada sob outra conta de usuário do Linux (como o usuário `root` ou uma conta administrativa genérica de TI), os arquivos de código Python não exigirão qualquer alteração, pois utilizam caminhos relativos. No entanto, as seguintes configurações de infraestrutura devem ser adaptadas:

### A. Caminhos Físicos e Diretório de Trabalho (Systemd)
No arquivo `/etc/systemd/system/orbis-deploy.service`, atualize os parâmetros de usuário e diretório de trabalho:
* Altere `User=lucas` para `User=root` (ou o usuário correspondente).
* Altere `/home/lucas/orbis-deploy` para `/root/orbis-deploy` (ou a pasta home correspondente).

### B. Criação do Link Simbólico
O comando de link simbólico deve refletir a localização dos arquivos instaladores na home do novo usuário:
```bash
ln -s /root/CENTBrowser2_1_7 /root/orbis-deploy/aplicativos/CENTBrowser2_1_7
```

### C. Permissões de Segurança (.env)
Garanta que o proprietário do arquivo `.env` corresponda ao usuário configurado no Systemd:
```bash
chown root:root /root/orbis-deploy/.env
chmod 600 /root/orbis-deploy/.env
```
