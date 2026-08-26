# Manual de Implantação e Operação em Produção: Orbis Deploy
**Hospital Municipal São José**  
**Área de Tecnologia da Informação**  
**Criado por:** Lucas de Souza Weber  
**Versão:** 1.1 | **Ano:** 2026

Este documento fornece as instruções arquiteturais e passos rigorosos para implantar a plataforma **Orbis Deploy** do zero em um servidor de produção Linux. A arquitetura aqui definida garante segurança (TLS, proxy reverso, permissões estritas) e alta disponibilidade (Systemd).

---

## 1. Pré-Requisitos do Servidor Linux

### A. Sistema Operacional e Conectividade
* **SO:** Ubuntu Server 22.04 LTS, Debian 12 ou RHEL 9.
* **Rede:** O servidor precisa de tráfego liberado para a subrede das estações clínicas nas seguintes portas:
  * **TCP 445 (SMB):** Necessário para a manipulação de arquivos no `C$`.
  * **TCP 5985/5986 (WinRM HTTP/HTTPS):** Necessário para coleta de inventário e execução de comandos remotos.
  * **ICMP (Ping):** Necessário para varredura de subrede e validação pre-flight.
* **Rede Air-Gapped / Intranet:** O sistema opera perfeitamente em ambientes sem acesso à internet, realizando a resolução de subrede via servidor de aplicações interno (`SERVIDOR_APLICATIVOS`) ou hostname local.

### B. Dependências do SO
Instale os pacotes básicos de rede e o Nginx:

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv smbclient iputils-ping git nginx
```

---

## 2. Preparação do Projeto e Ambiente Python

1. **Crie a pasta do projeto** utilizando o usuário administrativo do serviço de automação (ex: `orbis` ou `admin_it`):
   ```bash
   sudo mkdir -p /opt/orbis-deploy
   sudo chown $USER:$USER /opt/orbis-deploy
   cd /opt/orbis-deploy
   ```

2. **Clone o repositório privado do GitHub:**
   Como o repositório é privado (`byweber/orbis-deploy`), você precisa autenticar.

   **Opção A: Usando Personal Access Token (PAT - Mais simples)**
   No GitHub, vá em *Settings > Developer settings > Personal access tokens (Tokens (classic))* e gere um token com escopo `repo`. Use ele como senha na clonagem HTTPS:
   ```bash
   git clone https://github.com/byweber/orbis-deploy.git .
   # O terminal pedirá seu username (byweber) e a Password (cole o Token gerado aqui)
   ```

   **Opção B: Usando Chave SSH (Deploy Key - Mais seguro)**
   Gere uma chave no servidor e adicione a chave pública (`.pub`) nas configurações de *Deploy Keys* do seu repositório no GitHub:
   ```bash
   ssh-keygen -t ed25519 -C "servidor-producao"
   cat ~/.ssh/id_ed25519.pub # Copie a saída e cole no GitHub
   git clone git@github.com:byweber/orbis-deploy.git .
   ```

2. **Crie a estrutura de diretórios em runtime:**
   ```bash
   mkdir -p atalhos relatorios logs aplicativos
   ```

3. **Inicie o ambiente virtual (VENV):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

## 3. Segurança e Permissões Críticas

O Orbis Deploy manipula credenciais do Active Directory. Segurança é inegociável.

1. **Blindagem do Arquivo `.env` (Se utilizado)**
   O `.env` (que guarda a senha padrão de serviço) não deve ser legível por outros usuários.
   ```bash
   touch .env
   # Adicione ORBIS_USER e ORBIS_PASSWORD no arquivo
   chmod 600 .env
   ```
   *Nota de Segurança:* O sistema desempacota automaticamente aspas simples ou duplas ao redor dos valores no `.env`. Senhas do AD com aspas no corpo são mantidas intactas.

2. **Restrição de Acesso ao Diretório e Logs**
   ```bash
   sudo chown -R $USER:$USER /opt/orbis-deploy
   chmod 750 /opt/orbis-deploy
   ```
   *Gerenciamento de Logs:* O log ativo do painel (`logs/auditoria_painel.log`) possui proteção contra exclusão durante limpezas de rotação de histórico. Scripts de instalação temporários são gerados isoladamente dentro de `logs/`.

---

## 4. Configuração como Serviço de Sistema (Systemd)

Para garantir que o Orbis Deploy reinicie automaticamente em caso de falha e inicialize no boot do servidor, crie o serviço.

1. **Crie o arquivo de serviço:**
   ```bash
   sudo nano /etc/systemd/system/orbis-deploy.service
   ```

2. **Insira as definições (ajuste `User=` e caminhos conforme seu ambiente):**
   ```ini
   [Unit]
   Description=Orbis Deploy - Painel Web de Automacao
   After=network.target

   [Service]
   User=lucas
   WorkingDirectory=/opt/orbis-deploy
   Environment="PATH=/opt/orbis-deploy/.venv/bin"
   
   # O parâmetro 127.0.0.1 impede acesso web externo ignorando o proxy
   ExecStart=/opt/orbis-deploy/.venv/bin/streamlit run app.py --server.port 8501 --server.address 127.0.0.1 --server.headless true
   
   Restart=always
   RestartSec=3

   [Install]
   WantedBy=multi-user.target
   ```

3. **Ative e inicie o serviço:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable orbis-deploy.service
   sudo systemctl start orbis-deploy.service
   sudo systemctl status orbis-deploy.service
   ```

---

## 5. Proxy Reverso e Criptografia (Nginx)

Como o sistema trafega senhas administrativas, a interface Streamlit deve ser acessada preferencialmente via **HTTPS**. Caso não possua um certificado corporativo emitido por CA, você pode gerar um **Certificado Autoassinado** em 1 segundo ou utilizar temporariamente **HTTP Simples**.

---

### Opção A: Gerar Certificado Autoassinado (Recomendado)

Rode o comando abaixo no terminal do servidor Linux para gerar um certificado SSL autoassinado válido por 365 dias:

```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/orbis-deploy.key \
  -out /etc/ssl/certs/orbis-deploy.crt \
  -subj "/CN=orbis-deploy/O=HMSJ/OU=TI"
```

Em seguida, crie o arquivo de configuração do Nginx:
```bash
sudo rm -f /etc/nginx/sites-enabled/default
sudo nano /etc/nginx/sites-available/orbis-deploy
```

Cole o conteúdo HTTPS:
```nginx
server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name _;

    ssl_certificate /etc/ssl/certs/orbis-deploy.crt;
    ssl_certificate_key /etc/ssl/private/orbis-deploy.key;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        
        # Suporte a WebSockets (Obrigatório para o Streamlit)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

### Opção B: Usar Apenas HTTP (Sem HTTPS / Sem Certificado)

Caso deseje rodar em HTTP direto (porta 80):

```bash
sudo rm -f /etc/nginx/sites-enabled/default
sudo nano /etc/nginx/sites-available/orbis-deploy
```

Cole o conteúdo HTTP:
```nginx
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        
        # Suporte a WebSockets (Obrigatório para o Streamlit)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

### Ativar e Reiniciar o Nginx (Válido para ambas as opções):

```bash
sudo ln -sf /etc/nginx/sites-available/orbis-deploy /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 6. Preparação das Estações de Trabalho (GPO AD)

A comunicação com os computadores clientes depende de regras pré-definidas no Firewall do Windows e ativação do protocolo de gerenciamento.

### Configuração Obrigatória via GPO:
1. **Firewall:** Permitir entrada na porta **TCP 445 (SMB)** a partir do IP do servidor Orbis Deploy.
2. **WinRM:** Executar o script de habilitação remota nas estações.

**Script PowerShell para Estações:**
*(Disponível para download diretamente na aba "Suporte" da interface do Orbis Deploy)*

```powershell
# 1. Habilita o WinRM HTTP (5985)
Enable-PSRemoting -Force -SkipNetworkProfileCheck

# 2. Configura Firewall Local
$firewallRule = Get-NetFirewallRule -Name "WINRM-HTTP-In-TCP-NoScope" -ErrorAction SilentlyContinue
if (-not $firewallRule) {
    New-NetFirewallRule -DisplayName "Orbis Deploy - WinRM HTTP" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5985 -RemoteAddress "Any" -Enabled True
}

# ---
# MIGRAÇÃO PARA HTTPS/5986 (Conformidade LGPD) - Altamente Recomendado:
# $cert = New-SelfSignedCertificate -DnsName $env:COMPUTERNAME -CertStoreLocation Cert:\LocalMachine\My
# New-Item -Path WSMan:\Localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint $cert.Thumbprint -Force
# New-NetFirewallRule -DisplayName "Orbis Deploy - WinRM HTTPS" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5986 -RemoteAddress "Any" -Enabled True
```
> **Atenção:** Se optar por habilitar o WinRM via HTTPS (5986) nas estações, edite o arquivo `config.py` no servidor Linux alterando a variável `WINRM_SSL = True` e reinicie o serviço systemd. Nenhuma outra mudança de código é necessária.

---

## 7. Checklist de Validação Final

1. [ ] **Acesso:** Acesse `https://<ip_ou_dominio_do_servidor>` pelo navegador. A conexão deve ser segura.
2. [ ] **Pre-flight:** Faça login usando uma conta de administrador do domínio. O painel deve abrir (indicando validação de rede OK).
3. [ ] **Testes de Módulos:** Use a aba "Configurações" para testar leitura/escrita em `limpeza.txt`.
4. [ ] **Desempenho:** Teste o botão "Ping Sweep" (Descoberta de Rede). Se estiver falhando, verifique as permissões de roteamento e porta 445 no Firewall da rede hospitalar.

---
*Fim do Manual de Produção*
