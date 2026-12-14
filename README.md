# 🎭 Palco em Cena

**Sistema de gerenciamento de apresentações e avaliação do desenvolvimento artístico de alunos de teatro.**

O Palco em Cena é uma aplicação web desenvolvida para auxiliar escolas e grupos de teatro na organização de turmas, apresentações e avaliações artísticas.

A plataforma permite que professores acompanhem a evolução dos alunos por meio de avaliações individuais e coletivas, enquanto os estudantes podem consultar seus próprios resultados e acompanhar seu desenvolvimento.

Para instruções de uso, consulte [Como usar o Palco em Cena](#como-usar-o-palco-em-cena). Para entender a arquitetura, preparar o ambiente de desenvolvimento e trabalhar no código, consulte o [Guia do projeto](docs/GUIA_DO_PROJETO.md).

---

## 📌 Funcionalidades

- **Autenticação:** acesso ao sistema por meio de e-mail e senha.
- **Gerenciamento de usuários:** administração de contas e perfis.
- **Gerenciamento de turmas:** organização dos alunos em grupos.
- **Apresentações:** cadastro de apresentações, descrição, data e participantes.
- **Avaliações individuais:** acompanhamento do desempenho de cada aluno.
- **Avaliações coletivas:** avaliação do desempenho geral de uma apresentação.
- **Rascunhos e publicação:** avaliações podem ser salvas como rascunho e publicadas após revisão.
- **Visualização de resultados:** consulta às avaliações conforme o perfil de acesso.
- **Interface responsiva:** adaptação para computadores, tablets e celulares.
- **Cliente nativo para Windows:** interface em PyWebView com navegação em telas independentes.
- **Consulta offline:** cache local do último conjunto de dados autorizado pela API.
- **Sessão persistente:** Windows e Android restauram a última sessão local ao abrir o aplicativo, sem solicitar a senha novamente a cada inicialização.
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
│       └── css/
│           └── style.css
│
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

Configure as variáveis necessárias no arquivo `.env`, conforme as instruções do projeto.

**Importante:** não compartilhe seu arquivo `.env`, pois ele pode conter informações sensíveis.

### 6. Inicializar o banco de dados

Siga as instruções de inicialização do banco de dados descritas no arquivo `INSTRUCOES.txt` do projeto.

### 7. Executar a aplicação

```bash
.venv\Scripts\Activate.ps1
python servidor.py
```

Acesse no navegador o endereço local indicado pelo Flask no terminal.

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

O cliente e seus arquivos de suporte serão gerados em `dist/PalcoEmCenaWindows/`. Distribua a pasta inteira, não somente o executável. O cliente se conecta ao servidor web; o endereço padrão é `http://127.0.0.1:5000` e pode ser alterado por `PALCO_API_URL`.

O cache e as credenciais offline do aplicativo empacotado ficam em `%LOCALAPPDATA%\PalcoEmCena\ClienteWindows`, fora dos arquivos temporários do PyInstaller.

### Criar o executável do servidor para Windows

O servidor é um processo separado do cliente nativo. Para empacotá-lo com console, instale as dependências de build no ambiente principal:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\build_server_windows.bat
```

O executável do servidor será gerado em `dist/PalcoEmCenaServer/`. Copie `.env.example` para `.env` nessa pasta e defina uma `SECRET_KEY` longa e aleatória. Na primeira execução, inicialize a base de dados e crie a conta administrativa:

```powershell
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe init-db
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe migrar-turmas
.\dist\PalcoEmCenaServer\PalcoEmCenaServer.exe create-admin
```

Inicie o servidor executando `PalcoEmCenaServer.exe`; o terminal permanece aberto para mostrar mensagens e permitir encerrar com `Ctrl+C`. Por padrão, ele escuta em `0.0.0.0:5000` e anuncia o serviço Palco em Cena por mDNS para permitir que celulares na mesma rede o encontrem automaticamente. O banco fica em `%LOCALAPPDATA%\PalcoEmCena\instance\palco.db`.

## 📦 Releases e downloads

Os executáveis publicados ficam na [página Releases do GitHub](https://github.com/Patricker487/palco-em-cena/releases). Os ativos e instruções podem variar por versão; confira as notas da release antes de instalar. Os APKs beta são builds de depuração para testes, não versões de produção. O código Android deste repositório está na versão `1.0.0-beta.3` (`versionCode` 3); isso não significa que um APK dessa versão já esteja publicado na página de releases.

Esta versão do código melhora a abertura do painel Windows com a sessão salva, deixando a montagem das listas para quando cada seção é aberta. A sincronização continua em segundo plano; não há alteração no servidor.

### Instalar o APK para testes

Baixe o APK Android na página Releases e abra-o no celular. Se solicitado, autorize temporariamente a instalação de aplicativos da origem usada para abrir o arquivo. O servidor precisa estar em execução; o app procura automaticamente o servidor Palco em Cena na rede local, sem pedir endereço IP. O celular e o computador servidor devem estar na mesma rede Wi-Fi. Se o Windows solicitar, permita o acesso do servidor à rede privada. Roteadores com isolamento de clientes, redes de convidados ou bloqueio de multicast podem impedir a descoberta.

**Aviso:** o APK beta é assinado com a chave de depuração e serve para testes; não é uma versão final para distribuição pública ou publicação na Play Store. O cliente Android não inicia o servidor.

## Como usar o Palco em Cena

1. **Inicie o servidor** no computador que hospeda o banco de dados. O servidor precisa continuar aberto enquanto os clientes estiverem em uso.
2. **Abra o cliente**:
   - No Windows, extraia o pacote completo do cliente e execute `PalcoEmCenaWindows.exe`.
   - No Android, instale o APK. O celular e o computador servidor precisam estar na mesma rede local para a descoberta automática.
   - Também é possível usar a aplicação web pelo endereço do servidor.
3. **Entre com sua conta.** No primeiro acesso, o servidor deve estar disponível para validar o e-mail e a senha. A criação de contas é feita pelo administrador.
4. **Use as opções liberadas para seu perfil.** Administradores gerenciam contas, professores trabalham com turmas, apresentações e avaliações, e alunos consultam seus resultados.
5. **Nas próximas aberturas**, Windows e Android restauram a sessão e mostram os dados locais antes de tentar sincronizar em segundo plano. Sem conexão, os dados sincronizados anteriormente ficam disponíveis para consulta; alterações exigem conexão.
6. **Em dispositivos compartilhados, selecione Sair.** Isso desativa a restauração automática da sessão. O cache local permanece disponível para um próximo login no mesmo dispositivo.

No computador, o servidor é iniciado separadamente do cliente Windows. Para testar na mesma máquina, inicie o servidor e depois abra o cliente; para acessar pela rede local, permita o servidor na rede privada do Firewall do Windows. Não exponha o servidor diretamente à internet sem configurar HTTPS e controles de segurança apropriados.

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

O cliente fica em `cliente_windows/` e utiliza PyWebView com HTML, CSS e JavaScript.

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
- Os dados da última sincronização ficam em `%LOCALAPPDATA%\PalcoEmCena\ClienteWindows\dados_locais.db` no executável empacotado; ao executar o código-fonte, ficam em `cliente_windows/dados_locais.db`.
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

O projeto Android fica isolado em `cliente_mobile/` e consome a API existente; ele não inicia nem incorpora o servidor. O app reutiliza `cliente_windows/interface/`, a mesma interface responsiva do cliente Windows, dentro de um WebView nativo. O servidor anuncia `_palcoemcena._tcp.local.` por mDNS; o app procura esse serviço na rede local, valida `/api/v1/status` e usa `/api/v1/auth/login` e `/api/v1/sync`. Não é necessário configurar o IP no celular. O aplicativo requer Android 8.0 ou superior.

Abra `cliente_mobile/` no Android Studio, instale o Android SDK 35 e use **Build > Build Bundle(s) / APK(s) > Build APK(s)**. O APK de depuração será gerado em `cliente_mobile/app/build/outputs/apk/debug/app-debug.apk`. Para compilar pela linha de comando, com JDK 17+ configurado:

```powershell
cd cliente_mobile
.\gradlew.bat assembleDebug
```

O aplicativo oferece as telas e operações do cliente Windows, conforme o perfil autorizado pela API. A sessão é restaurada automaticamente entre inicializações e o painel abre primeiro com os dados locais; a sincronização com o servidor ocorre em segundo plano. O token e o cache local são protegidos com AES-GCM usando uma chave do Android Keystore, e a senha não é armazenada para esse fim. O cache mais recente permanece disponível somente para leitura quando offline. O botão **Sair** desativa a restauração automática sem apagar os dados offline. Os tokens expiram após sete dias; se expirarem sem conexão, o app permanece no modo offline até um novo login. Como a sessão é retomada sem pedir senha, proteja o dispositivo e use **Sair** em aparelhos compartilhados. O APK gerado é de depuração para testes, não uma compilação de lançamento. A descoberta automática requer que o celular e o servidor estejam na mesma rede local com multicast mDNS permitido.

O app aceita endereços HTTP para servidores locais, mas o tráfego HTTP não é criptografado. Use HTTPS fora de uma rede local confiável.

## 🎯 Objetivo do projeto

Este projeto foi desenvolvido como uma aplicação prática para organização de atividades teatrais, buscando aplicar conhecimentos de desenvolvimento web, banco de dados, autenticação, controle de acesso e construção de interfaces responsivas.

Também representa uma oportunidade de aprofundar conhecimentos em desenvolvimento de software e construir um projeto funcional para portfólio.

## 👨‍💻 Desenvolvedor

**Patrick**

- GitHub: [@Patricker487](https://github.com/Patricker487)
- Repositório: [Palco em Cena](https://github.com/Patricker487/palco-em-cena)

---

*Palco em Cena — Desenvolvimento artístico em foco.*
