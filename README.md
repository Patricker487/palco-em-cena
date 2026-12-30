# 🎭 Palco em Cena

**Sistema de gerenciamento de apresentações e de avaliação do desenvolvimento artístico de estudantes de teatro.**

O Palco em Cena é uma aplicação web desenvolvida para ajudar escolas e grupos teatrais a organizar turmas, apresentações e avaliações artísticas.

A plataforma permite que professores acompanhem a evolução dos estudantes por meio de avaliações individuais e coletivas. Os estudantes podem consultar os próprios resultados e acompanhar seu desenvolvimento.

Para saber como usar o aplicativo, consulte [Como usar o Palco em Cena](#como-usar-o-palco-em-cena). Para conhecer a arquitetura, preparar o ambiente de desenvolvimento e trabalhar no código, consulte o [Guia do projeto](docs/GUIA_DO_PROJETO.md).

---

## 📌 Funcionalidades

- **Autenticação:** acesso ao sistema por meio de e-mail e senha.
- **Gerenciamento de usuários:** administração de contas e perfis.
- **Gerenciamento de turmas:** organização dos alunos em grupos.
- **Apresentações:** cadastro de apresentações, descrição, data e participantes.
- **Avaliações individuais:** acompanhamento do desempenho de cada aluno.
- **Avaliações coletivas:** avaliação do desempenho geral de uma apresentação.
- **Rascunhos e publicação:** as avaliações podem ser salvas como rascunho e publicadas após revisão.
- **Visualização de resultados:** consulta às avaliações conforme o perfil de acesso.
- **Interface responsiva:** adaptação para computadores, tablets e celulares.
- **Cliente nativo para Windows:** interface em PyWebView com navegação em telas independentes.
- **Consulta offline:** cache local do último conjunto de dados autorizado pela API.
- **Sessão persistente:** os clientes Windows e Android restauram a sessão local ao iniciar, sem solicitar a senha novamente a cada abertura.
- **Escrita online:** administração de usuários, apresentações e avaliações diretamente pelo servidor.
- **Bloqueio offline:** cadastro e alteração de dados não são enviados sem conexão com o servidor.
- **Aplicativo Android:** cliente móvel que reutiliza a interface responsiva do cliente Windows e encontra o servidor automaticamente na rede local.

## 👥 Perfis de acesso

O sistema possui três perfis:

| Perfil | Permissões |
|---|---|
| Administrador | Gerenciamento de usuários e acesso administrativo. |
| Professor | Gerenciamento de apresentações e avaliações. |
| Aluno | Consulta às próprias avaliações e às avaliações coletivas das apresentações em que participa. |

## 🎯 Critérios de avaliação

As avaliações artísticas utilizam notas de 1 a 10, considerando cinco critérios:

1. Interpretação
2. Expressão corporal
3. Dicção
4. Criatividade
5. Presença de palco

Os professores também podem adicionar observações para registrar pontos positivos e aspectos que podem ser desenvolvidos.

**O objetivo não é criar rankings, mas incentivar o aprendizado e a evolução artística.**

## 🛠️ Tecnologias utilizadas

- **Python** — linguagem de programação.
- **Flask** — framework para desenvolvimento web.
- **SQLite** — banco de dados.
- **HTML5** — estrutura das páginas.
- **CSS3** — estilização e responsividade.
- **Jinja2** — renderização de páginas dinâmicas.
- **PyWebView** — janela nativa do cliente para Windows.
- **Requests** — comunicação HTTP entre o cliente Windows e a API.
- **Waitress** — servidor HTTP para uso em rede local.

## 📁 Estrutura do projeto

```text
palco-em-cena/
│
├── models/
│   ├── __init__.py
│   ├── avaliacao.py
│   ├── turma.py
│   └── usuario.py
│
├── routes/
│   ├── __init__.py
│   ├── admin.py
│   ├── api.py
│   ├── auth.py
│   ├── avaliacoes.py
│   ├── dashboard.py
│   └── turmas.py
│
├── cliente_windows/
│   ├── main.py
│   ├── requirements.txt
│   └── interface/
│       ├── app.js
│       ├── cliente.css
│       ├── index.html
│       ├── logo-teatro.jpeg
│       └── css/
│           └── style.css
│
├── cliente_mobile/
│   └── app/                     Aplicativo Android
│
├── docs/
│   └── GUIA_DO_PROJETO.md       Arquitetura e instruções para desenvolvimento
│
├── tests/                       Testes automatizados
├── static/
│   └── css/
│       └── style.css
│
├── templates/
│   ├── admin/
│   ├── avaliacoes/
│   ├── turmas/
│   ├── base.html
│   ├── dashboard.html
│   └── login.html
│
├── instance/
├── .env.example
├── .gitignore
├── app.py
├── config.py
├── extensions.py
├── network_discovery.py
├── requirements.txt
├── servidor.py
└── README.md
```

## 🚀 Como executar o projeto

### 1. Pré-requisitos

- Python instalado.
- Git instalado.
- Editor de código, como Visual Studio Code.

### 2. Clonar o repositório

```bash
git clone https://github.com/Patricker487/palco-em-cena.git
```

Entre na pasta:

```bash
cd palco-em-cena
```

### 3. Criar um ambiente virtual

No Windows:

```powershell
python -m venv .venv
```

Ative o ambiente:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 5. Configurar as variáveis de ambiente

Crie uma cópia do arquivo de exemplo:

```powershell
Copy-Item .env.example .env
```

Defina uma chave secreta forte em `SECRET_KEY` no arquivo `.env`.

**Importante:** não compartilhe seu arquivo `.env`, pois ele pode conter informações sensíveis.

### 6. Inicializar o banco e criar o administrador

Execute os comandos abaixo uma vez, no terminal com o ambiente virtual ativado:

```powershell
python servidor.py init-db
python servidor.py migrar-turmas
python servidor.py create-admin
```

### 7. Executar a aplicação

```bash
.venv\Scripts\Activate.ps1
python servidor.py
```

Acesse `http://127.0.0.1:5000` no navegador. Para conectar de outro dispositivo na rede local, use o endereço IP do computador que executa o servidor.

Para executar apenas durante o desenvolvimento, também é possível usar:

```powershell
python app.py
```

### Criar o aplicativo nativo para Windows

O aplicativo nativo é o cliente PyWebView em `cliente_windows/main.py`. Ele é empacotado em modo `--windowed`, abrindo a janela do Palco em Cena sem uma janela de console.

```powershell
python -m venv cliente_windows\.venv
cliente_windows\.venv\Scripts\python.exe -m pip install -r cliente_windows\requirements-build.txt
.\build_windows.bat
```

O cliente e seus arquivos de suporte serão gerados em `dist/PalcoEmCenaWindows/`. Distribua a pasta inteira, não somente o executável. O ícone do executável usa `cliente_windows/assets/palco-em-cena.ico`, derivado da logo do projeto. O cliente se conecta ao servidor web; o endereço padrão é `http://127.0.0.1:5000` e pode ser alterado por `PALCO_API_URL`.

O cache e as credenciais offline do aplicativo empacotado ficam em `%LOCALAPPDATA%\PalcoEmCena\ClienteWindows`, fora dos arquivos temporários do PyInstaller.

### Criar o executável do servidor para Windows

O servidor é um processo separado do cliente nativo. Para empacotá-lo com console, instale as dependências de build no ambiente principal:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\build_server_windows.bat
```

O executável do servidor será gerado em `dist/PalcoEmCenaServer/`. Copie `.env.example` para `.env` nessa pasta e defina uma chave secreta (`SECRET_KEY`) longa e aleatória. Na primeira execução, inicialize o banco de dados e crie a conta de administrador:

```powershell
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe init-db
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe migrar-turmas
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe create-admin
```

Inicie o servidor executando `PalcoEmCenaServer.exe`; o terminal permanece aberto para mostrar mensagens e permitir encerrar com `Ctrl+C`. Por padrão, ele escuta em `0.0.0.0:5000` e anuncia o serviço Palco em Cena por mDNS para permitir que celulares na mesma rede o encontrem automaticamente. O banco fica em `%LOCALAPPDATA%\PalcoEmCena\instance\palco.db`.

## 📦 Versão beta.4: downloads

Os pacotes de teste da versão `v1.0.0-beta.4` estão na [página Releases do GitHub](https://github.com/Patricker487/palco-em-cena/releases/tag/v1.0.0-beta.4):

- **Cliente Windows:** baixe e extraia o ZIP completo. Execute `PalcoEmCenaWindows.exe` dentro da pasta extraída; não mova o executável para fora dela.
- **Android:** baixe o APK de depuração e instale-o em um dispositivo Android 8.0 ou posterior.
- **SHA256SUMS.txt:** contém os hashes SHA-256 do ZIP Windows e do APK para conferir os downloads.

Esta versão usa a logo do projeto como ícone do executável Windows e do launcher Android. A tela de boas-vindas mantém o login sob demanda; as sessões salvas são restauradas com os dados locais antes da sincronização em segundo plano. O primeiro login online não exige cache anterior. O servidor não mudou nesta versão; o pacote do servidor Windows permanece nos ativos da [v1.0.0-beta.2](https://github.com/Patricker487/palco-em-cena/releases/tag/v1.0.0-beta.2).

### Instalar o APK para testes

Baixe o APK Android na página Releases e abra-o no celular. Se solicitado, autorize a instalação de aplicativos da fonte usada para abrir o arquivo. O servidor precisa estar em execução. O aplicativo localiza automaticamente o servidor Palco em Cena na rede local, sem pedir o endereço IP. O celular e o computador que hospeda o servidor devem estar na mesma rede Wi-Fi. Se o Windows solicitar, permita o acesso do servidor à rede privada. O isolamento entre dispositivos, redes de convidados ou o bloqueio de tráfego multicast pelo roteador podem impedir a descoberta.

**Aviso:** o APK beta é assinado com uma chave de depuração e serve apenas para testes. Não é uma versão final para distribuição pública nem para publicação na Google Play. O aplicativo Android não inicia o servidor.

## Como usar o Palco em Cena

1. **Inicie o servidor** no computador que hospeda o banco de dados. Ele precisa permanecer em execução enquanto os clientes estiverem em uso.
2. **Abra o cliente**:
   - No Windows, extraia o pacote completo do cliente e execute `PalcoEmCenaWindows.exe`.
   - No Android, instale o APK. O celular e o computador servidor precisam estar na mesma rede local para a descoberta automática.
   - Também é possível acessar a aplicação web pelo endereço do servidor, por exemplo, `http://192.168.1.10:5000`.
3. **Na tela inicial, escolha “Já tenho uma conta · Fazer login”.** Não é necessário ter cache salvo para o primeiro login: com o servidor acessível, informe o e-mail e a senha cadastrados pela administração. O cache local é criado após a primeira sincronização. Sem servidor, o app continua abrindo na tela inicial; para entrar offline, é necessário que já existam dados sincronizados neste dispositivo.
4. **Use as opções liberadas para seu perfil.** Administradores gerenciam contas, professores trabalham com turmas, apresentações e avaliações, e alunos consultam seus resultados.
5. **Nas próximas aberturas**, os clientes Windows e Android restauram a sessão e mostram os dados locais antes de iniciar a sincronização em segundo plano. Sem conexão, os dados da última sincronização continuam disponíveis para consulta; para fazer alterações, é necessário conectar-se ao servidor.
6. **Em dispositivos compartilhados, selecione Sair.** Isso desativa a restauração automática da sessão. O cache local permanece disponível para um próximo login no mesmo dispositivo.

O servidor é iniciado separadamente do cliente Windows. Para testar no mesmo computador, inicie o servidor e, em seguida, abra o cliente. Para acessar pela rede local, permita o servidor na rede privada do Firewall do Windows. Não exponha o servidor diretamente à internet sem configurar HTTPS e as medidas de segurança necessárias.

## 🔌 API REST

A API utiliza o prefixo `/api/v1` e autenticação Bearer por token de sete dias.

Endpoints implementados:

| Método | Endpoint | Permissão |
|---|---|---|
| `GET` | `/api/v1/status` | Público |
| `POST` | `/api/v1/auth/login` | Público |
| `GET` | `/api/v1/auth/me` | Usuário autenticado |
| `GET/POST` | `/api/v1/usuarios` | Administrador |
| `PUT/PATCH` | `/api/v1/usuarios/<id>` | Administrador |
| `POST` | `/api/v1/usuarios/<id>/alternar-status` | Administrador |
| `GET` | `/api/v1/turmas` | Administrador ou professor |
| `GET` | `/api/v1/turmas/<id>` | Administrador ou professor |
| `GET/POST` | `/api/v1/apresentacoes` | Consulta autenticada; escrita por equipe |
| `GET` | `/api/v1/avaliacoes` | Perfil autorizado |
| `POST` | `/api/v1/apresentacoes/<id>/avaliacoes` | Administrador ou professor |
| `POST` | `/api/v1/avaliacoes/<id>/publicar` | Administrador ou professor |
| `GET` | `/api/v1/sync` | Usuário autenticado |

As autorizações são validadas no servidor. Os filtros por perfil também são aplicados em `/api/v1/sync`, que fornece o conjunto autorizado ao cliente Windows.

## 🖥️ Cliente Windows

O cliente está em `cliente_windows/` e usa PyWebView com HTML, CSS e JavaScript.

Instale suas dependências em um ambiente separado:

```powershell
python -m venv cliente_windows\.venv
cliente_windows\.venv\Scripts\Activate.ps1
pip install -r cliente_windows\requirements.txt
python cliente_windows\main.py
```

Por padrão, o cliente tenta acessar `http://127.0.0.1:5000`. O endereço pode ser alterado pela variável de ambiente:

```powershell
$env:PALCO_API_URL="http://IP-DO-SERVIDOR:5000"
python cliente_windows\main.py
```

O cliente possui telas independentes para Início, Usuários, Turmas, Apresentações e Avaliações. A navegação, contadores e formulários seguem a mesma identidade visual e regras de perfil da aplicação web.

### Modo offline

- O cliente autentica contas previamente utilizadas com hash local.
- No executável empacotado, os dados da última sincronização ficam em `%LOCALAPPDATA%\PalcoEmCena\ClienteWindows\dados_locais.db`. Ao executar o código-fonte, ficam em `cliente_windows/dados_locais.db`.
- A sessão permanece salva entre inicializações; o token é protegido pelo Windows DPAPI e a senha não é armazenada.
- Na reabertura, o painel carrega primeiro o cache local e tenta sincronizar em segundo plano.
- Turmas, apresentações e avaliações são exibidas somente para leitura.
- Cadastro, edição, publicação e ativação/desativação ficam bloqueados sem conexão.
- O botão **Sair** encerra a sessão automática, mas não apaga o cache nem a conta offline.
- Os tokens da API expiram após sete dias; quando expirados, o cliente abre com os dados offline até um novo login.

---

## 📱 Interface responsiva

O Palco em Cena foi desenvolvido com uma interface adaptável a diferentes tamanhos de tela, buscando manter a navegação e a legibilidade em dispositivos móveis e computadores.

## 🤖 Aplicativo Android

O projeto Android fica em `cliente_mobile/` e consome a API existente; ele não inicia nem incorpora o servidor. O aplicativo reutiliza `cliente_windows/interface/`, a mesma interface responsiva do cliente Windows, em um WebView nativo. O servidor anuncia `_palcoemcena._tcp.local.` por mDNS. O aplicativo procura esse serviço na rede local, verifica `/api/v1/status` e usa `/api/v1/auth/login` e `/api/v1/sync`. Não é necessário configurar o endereço IP no celular. O aplicativo requer Android 8.0 ou posterior.

Abra `cliente_mobile/` no Android Studio, instale o Android SDK 35 e selecione **Build > Build Bundle(s) / APK(s) > Build APK(s)**. O ícone adaptativo do app usa a logo do projeto. O APK de depuração será gerado em `cliente_mobile/app/build/outputs/apk/debug/app-debug.apk`. Para compilar pela linha de comando, configure o JDK 17 ou posterior:

```powershell
cd cliente_mobile
.\gradlew.bat assembleDebug
```

O aplicativo oferece as mesmas telas e operações do cliente Windows, respeitando o perfil autorizado pela API. Um primeiro login online não depende de cache existente; o cache é criado quando a sincronização inicial funciona. A sessão é restaurada automaticamente ao abrir o app; quando há cache, o painel o exibe primeiro e a sincronização com o servidor ocorre em segundo plano. O token e o cache local são protegidos por AES-GCM com uma chave do Android Keystore. A senha não é armazenada. O cache mais recente fica disponível somente para consulta quando não há conexão. O botão **Sair** desativa a restauração automática sem apagar os dados locais. Os tokens expiram após sete dias; se isso acontecer sem conexão, o app permanece no modo offline até que o usuário faça login novamente. Como a sessão é retomada sem solicitar a senha, proteja o dispositivo e use **Sair** em aparelhos compartilhados. O APK é uma versão de depuração para testes, não uma versão de lançamento. A descoberta automática exige que o celular e o servidor estejam na mesma rede local e que o tráfego multicast do mDNS seja permitido.

O app aceita endereços HTTP para servidores locais, mas o tráfego HTTP não é criptografado. Use HTTPS fora de uma rede local confiável.

## 🎯 Objetivo do projeto

Este projeto foi desenvolvido como uma aplicação prática para organizar atividades teatrais e aplicar conhecimentos de desenvolvimento web, bancos de dados, autenticação, controle de acesso e criação de interfaces responsivas.

Também é uma oportunidade de aprofundar conhecimentos em desenvolvimento de software e criar um projeto funcional para portfólio.

## 👨‍💻 Desenvolvedor

**Patrick**

- GitHub: [@Patricker487](https://github.com/Patricker487)
- Repositório: [Palco em Cena](https://github.com/Patricker487/palco-em-cena)

---

*Palco em Cena — Desenvolvimento artístico em foco.*
