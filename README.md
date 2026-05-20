# 🚀 OCI Auto-Hunter: Automação Total para Sempre-Grátis da Oracle Cloud

[![GitHub license](https://img.shields.io/github/license/mohankumarpaluru/oracle-freetier-instance-creation?color=brightgreen)](LICENSE)
[![Awesome](https://cdn.rawgit.com/sindresorhus/awesome/d7305f38d29fed78fa85652e3a63e154dd8e8829/media/badge.svg)](https://github.com/sindresorhus/awesome)

Este projeto foi desenhado para contornar o maior desafio da **Oracle Cloud Free Tier**: a indisponibilidade física de instâncias de alto desempenho (**VM.Standard.A1.Flex - ARM com até 4 OCPU e 24 GB de RAM**), que frequentemente retornam o erro de capacidade física esgotada (*"Out of host capacity"*).

Para evitar que você tenha que deixar o seu computador pessoal ligado 24 horas por dia rodando scripts de busca, este projeto implementa uma **Arquitetura de Orquestração em Duas Etapas (Host AMD -> Alvo ARM)**, automatizando todo o ciclo de vida na nuvem.

---

## 📐 Como Funciona? (Arquitetura em 2 Etapas)

```
[Seu Computador Local]
         │
         ▼ (Roda automate_orchestrator.py uma única vez)
[Oracle Cloud API]
         │
         ▼ (Lança automaticamente uma VM AMD de 1GB RAM Sempre Grátis)
[Hospedeiro Remoto AMD] ── Roda em loop em background (main.py) ──► [Pesquisa VM ARM 4 OCPU / 24GB]
         │                                                                   │
         ├──► Monitora status via Painel PowerShell                           ├──► Sucesso! Cria a máquina ARM
         └──► Atualiza status de contagem regressiva                          └──► Envia alertas (Discord/Telegram/E-mail)
```

1.  **Etapa 1 (Hospedeiro AMD Micro)**: Você roda o script local `automate_orchestrator.py` uma única vez. Ele lê suas configurações, empacota todos os scripts em memória (sem salvar nada exposto), solicita a criação de uma máquina gratuita AMD de 1 GB de RAM (`VM.Standard.E2.1.Micro`) e injeta todo o código via `Cloud-Init`.
2.  **Etapa 2 (Busca Infinita)**: A máquina AMD inicia na nuvem, instala as dependências, e assume a busca contínua pela máquina ARM (`VM.Standard.A1.Flex`). Assim que a Oracle libera recursos em sua região, a máquina ARM é criada e você recebe notificações em tempo real.

---

## 📂 Estrutura do Projeto

```
📁 Para Compartilhar
│
├── 📁 Automation_Engine/          # Módulos de orquestração local
│   ├── automate_orchestrator.py   # Lança e configura o Hospedeiro AMD via Cloud-Init
│   ├── check_resources.py         # Script utilitário para validar subrede/ADs no OCI
│   └── Oracle_Dashboard.ps1       # Dashboard Windows PowerShell rico para monitoramento via SSH
│
├── 📁 script/                     # Código que rodará no Hospedeiro AMD (ou Local)
│   ├── main.py                    # Script de busca contínua e integração com APIs OCI
│   ├── dashboard.py               # Painel visual TUI interativo para terminal Linux
│   ├── dashboard_stats.py         # Gerador de estatísticas JSON usado pelo PowerShell
│   ├── email_content.html         # Template HTML de e-mail enviado ao obter sucesso
│   ├── requirements.txt           # Dependências Python (oci, paramiko, requests)
│   ├── sample_oci_config          # Modelo de configuração de API do OCI
│   ├── oci.env                    # Variáveis de ambiente da infraestrutura
│   ├── setup_env.sh               # Inicializador de parâmetros interativo
│   └── setup_init.sh              # Script bootstrap para ambiente Linux
│
├── .gitignore                     # Proteção essencial contra vazamento de credenciais
└── README.md                      # Este manual de instruções
```

---

## 🛠️ Pré-requisitos & Configuração Inicial

### 1. Obter as Credenciais da Oracle Cloud (OCI API Key)
Para permitir que o script crie recursos na sua conta, você precisa de um par de chaves de API:
1.  Acesse o Console da Oracle Cloud.
2.  Clique no seu perfil (canto superior direito) > **Configurações do Usuário** (*My Profile*).
3.  No menu esquerdo inferior, clique em **Chaves de API** (*API Keys*) > **Adicionar Chave de API** (*Add API Key*).
4.  Baixe a **Chave Privada** (arquivo `.pem`) e salve-a com segurança em sua máquina.
5.  Copie o bloco de texto de configuração exibido (ele contém o `user`, `fingerprint`, `tenancy`, e `region`).

### 2. Obter o ID da Subrede (Subnet OCID)
O script de criação precisa saber em qual rede virtual (VCN) associar as placas de rede das máquinas:
1.  No console OCI, vá em **Networking** > **Virtual Cloud Networks**.
2.  Clique na sua VCN (ou crie uma caso não possua, o assistente padrão "Start VCN Wizard" cria uma em segundos).
3.  Clique em **Subnets** e copie o **OCID** da sua subrede pública (geralmente chamada de *Public Subnet-VCN*).

---

## 💻 Configurando os Arquivos Locais

Antes de iniciar, certifique-se de configurar os templates com os seus dados. **Nunca compartilhe ou suba seus dados reais no GitHub!**

### Passo 1: Configurar a Chave e Credenciais de API
1.  Renomeie o arquivo `script/sample_oci_config` para `script/oci_config`.
2.  Abra o arquivo e preencha com as informações copiadas na etapa de geração da API Key:
    ```ini
    [DEFAULT]
    user=ocid1.user.oc1..aaaaaaaaseu-user-ocid
    fingerprint=sua:assinatura:digital:aqui
    tenancy=ocid1.tenancy.oc1..aaaaaaaasua-tenancy-ocid
    region=us-ashburn-1
    key_file=X:\Caminho\Para\Sua\Chave_Privada_Baixada.pem
    ```
    *(Dica: Garanta que o caminho em `key_file` aponte exatamente para o arquivo `.pem` que você baixou).*

### Passo 2: Configurar o Ambiente de Infraestrutura
Abra o arquivo `script/oci.env` e preencha as variáveis cruciais:
*   `OCI_CONFIG`: Caminho absoluto ou relativo para o arquivo `oci_config` criado acima.
*   `OCT_FREE_AD`: Os Domínios de Disponibilidade elegíveis (ex: `AD-1, AD-2`).
*   `OCI_SUBNET_ID`: Cole o **Subnet OCID** copiado anteriormente.
*   `BOOT_VOLUME_SIZE`: O tamanho do volume de boot (Recomendado: `100` GB para a ARM, pois o total gratuito na conta é 200 GB e a AMD consumirá 50 GB).

*(Opcional) Configure notificações:*
*   **Discord**: Crie um Webhook no seu canal do Discord e cole a URL em `DISCORD_WEBHOOK`.
*   **Telegram**: Crie um bot via `@BotFather`, obtenha o token e seu User ID via `@myidbot` e insira-os em `TELEGRAM_TOKEN` e `TELEGRAM_USER_ID`.

---

## 🚀 Como Executar

### Método Recomendado: Execução Remota Automatizada (Etapa 1)

Este método lança o hospedeiro na nuvem de forma imediata e você pode desligar seu computador.

1.  Abra o terminal na pasta `Automation_Engine`.
2.  Instale o SDK da Oracle Cloud localmente:
    ```bash
    pip install oci
    ```
3.  Execute o orquestrador:
    ```bash
    python automate_orchestrator.py
    ```
4.  O script irá:
    *   Compactar o código com segurança.
    *   Criar a VM AMD `Oliveira-Labs-Automation-Host`.
    *   Subir todo o ambiente e iniciar a busca contínua em background.

### Método Alternativo: Executar Diretamente na Máquina Local (ou VM Manual)

Se preferir rodar manualmente na sua máquina local ou em uma VM já criada:
1.  Navegue até a pasta `script/`.
2.  Torne os scripts executáveis (se estiver no Linux):
    ```bash
    chmod +x setup_env.sh setup_init.sh
    ```
3.  Configure interativamente usando o assistente:
    ```bash
    ./setup_env.sh
    ```
4.  E inicie a busca em background com monitoramento de traps:
    ```bash
    ./setup_init.sh
    ```

---

## 📊 Monitorando a Execução

### Opção A: Painel do Windows PowerShell (A partir de sua máquina)
Se você usou a Etapa 1 e quer acompanhar o status sem abrir o console da Oracle:
1.  Abra o arquivo `Automation_Engine/Oracle_Dashboard.ps1`.
2.  Configure o IP público atribuído à sua máquina AMD em `$REMOTE_IP` e o caminho da sua chave SSH em `$SSH_KEY`.
3.  Execute o script no PowerShell:
    ```powershell
    .\Oracle_Dashboard.ps1
    ```
    Ele gerará um painel dinâmico atualizado a cada 60 segundos com a quantidade de tentativas efetuadas e status atual.

### Opção B: Painel do Terminal Linux (Dentro da máquina host)
Se estiver conectado via SSH no servidor:
```bash
python3 dashboard.py
```
Uma interface elegante de terminal informará o tempo total em execução, tentativas e uma contagem regressiva animada para a próxima chamada de API.

---

## 🔒 Boas Práticas de Segurança (Evitando Vazamentos)

> [!WARNING]  
> **A Oracle Cloud pune severamente contas que vazam chaves de API.**

Este repositório vem com um arquivo `.gitignore` configurado previamente para proteger sua conta. **NUNCA remova ou envie para o Git os seguintes arquivos:**
*   `oci_config` (contém chaves de acesso à API).
*   Chaves criptográficas privadas (`.pem` ou `.ppk`).
*   O arquivo real `oci.env` preenchido com tokens do Telegram ou e-mails.

Sempre distribua apenas os templates (`sample_oci_config` e instruções limpas) para seus amigos.

---

## 📄 Licença

Este projeto está licenciado sob a licença MIT. Sinta-se à vontade para compartilhar, modificar e colaborar com seus amigos! 🚀
