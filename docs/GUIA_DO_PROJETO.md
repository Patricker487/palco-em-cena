# Guia do projeto Palco em Cena

Este documento apresenta a arquitetura e os fluxos principais do repositório para quem vai executar, testar ou modificar o projeto. As instruções voltadas a quem só deseja usar o aplicativo estão no [README](../README.md#como-usar-o-palco-em-cena).

## Visão geral

O projeto tem um servidor Flask e três formas de acesso que compartilham os mesmos dados:

```text
Navegador ───────────────┐
Cliente Windows ─────────┼── HTTP/JSON ──> API Flask ──> SQLite do servidor
Aplicativo Android ──────┘                    │
                                      modelos e regras de acesso
```

- **Servidor:** contém autenticação, autorização, regras de negócio, persistência e interface web.
- **API REST:** oferece autenticação Bearer e operações JSON usadas pelos clientes nativos.
- **Cliente Windows:** executa a interface HTML/CSS/JavaScript em uma janela PyWebView e acessa a API pela rede.
- **Aplicativo Android:** exibe a mesma interface compartilhada em um WebView e encaminha as chamadas para a API por uma ponte Java.
- **Cliente web:** oferece acesso pelo navegador usando as páginas Flask/Jinja.

Os clientes Windows e Android não iniciam nem incorporam o servidor. O serviço precisa estar em execução à parte.

## Organização do repositório

```text
app.py                         Fábrica e configuração da aplicação Flask
servidor.py                    Inicialização de produção com Waitress e anúncio mDNS
config.py                      Configuração do Flask e banco de dados
extensions.py                  Instâncias compartilhadas de SQLAlchemy, Login e CSRF
models/                        Modelos de usuários, turmas, apresentações e avaliações
routes/                         Rotas web e endpoints da API REST
templates/                      Páginas HTML renderizadas pelo servidor
static/                         Recursos estáticos da interface web
network_discovery.py            Anúncio mDNS do servidor na rede local
cliente_windows/
  main.py                       Ponte Python da janela Windows para a API
  session_security.py           Proteção DPAPI dos dados da sessão no Windows
  interface/                    Interface compartilhada pelos clientes nativos
cliente_mobile/
  app/src/main/java/            Atividade Android, cliente HTTP e ponte JavaScript
  app/build.gradle              Configuração e versão do aplicativo Android
tests/                           Testes automatizados do servidor e cliente
build_windows.bat               Build do cliente Windows
build_server_windows.bat        Build do servidor Windows
```

## Servidor, banco e API

`app.py` cria a aplicação Flask, inicializa as extensões, registra os blueprints e define comandos CLI. As rotas web e da API usam os modelos em `models/`; a autorização da API é aplicada no servidor, não confiada ao cliente.

`servidor.py` carrega as configurações de `.env`, valida `SECRET_KEY`, inicia Waitress e anuncia `_palcoemcena._tcp.local.` para descoberta na rede local. Se o anúncio mDNS falhar, o servidor continua disponível pelo endereço e porta configurados.

O banco padrão usa SQLite. A configuração da conexão está em `config.py`. Comandos disponíveis:

```powershell
python servidor.py init-db
python servidor.py migrar-turmas
python servidor.py create-admin
python servidor.py
```

O token da API expira após sete dias. Os clientes usam `/api/v1/auth/login` para autenticar e `/api/v1/sync` para obter os dados autorizados ao perfil. As rotas de escrita verificam novamente o token e as permissões no servidor.

## Clientes nativos e sessão local

### Windows

`cliente_windows/main.py` implementa os métodos expostos ao JavaScript do PyWebView. A interface chama `restaurar_sessao` para ler a sessão local; a restauração deve permanecer independente da rede para não atrasar a abertura do painel. Depois da abertura, `sincronizar` tenta atualizar os dados com a API.

O token da sessão é protegido pelo Windows DPAPI. A senha não é salva: o login offline compara a senha informada com um hash local. A sessão e os dados ficam em `%LOCALAPPDATA%\PalcoEmCena\ClienteWindows` no executável empacotado. O cache offline é somente para leitura; operações de escrita exigem conexão.

### Android

`MainActivity.java` cria o WebView e liga a interface à `MobileApiBridge`. `ApiClient.java` faz as chamadas HTTP, e `LanServerDiscovery.java` localiza o servidor anunciado por mDNS. A `SecureStore` protege sessão e cache com AES-GCM e uma chave do Android Keystore. A sincronização usa execução em segundo plano e retorna o resultado à interface por callback.

### Interface compartilhada

`cliente_windows/interface/` contém `index.html`, `app.js` e os estilos usados tanto pelo cliente Windows quanto pelo Android. `android-bridge.js` adapta as chamadas assíncronas do Android; no Windows, o PyWebView expõe diretamente a API Python. Mantenha os dois clientes compatíveis ao alterar os nomes e formatos dos métodos.

Decisões que devem ser preservadas:

- Servidor e clientes são processos e componentes separados.
- O servidor é a autoridade final para identidade, permissões e gravações.
- O cache local permite consulta offline, mas não aceita gravações offline.
- A sessão abre a partir do armazenamento local; a sincronização deve ocorrer depois, sem bloquear a apresentação inicial do painel.
- A descoberta automática usa a rede local e não substitui autenticação.
- O logout desativa a retomada automática, sem apagar automaticamente o cache local.

## Preparar e executar em desenvolvimento

No PowerShell, na raiz do repositório:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure uma `SECRET_KEY` privada no `.env`, inicialize o banco e crie o administrador:

```powershell
python servidor.py init-db
python servidor.py migrar-turmas
python servidor.py create-admin
python servidor.py
```

Em outro terminal, execute o cliente Windows:

```powershell
python -m venv cliente_windows\.venv
cliente_windows\.venv\Scripts\Activate.ps1
python -m pip install -r cliente_windows\requirements.txt
python cliente_windows\main.py
```

Para validar as alterações Python:

```powershell
python -m unittest discover -s tests
```

Para preparar os builds:

- **Cliente Windows:** siga as dependências em `cliente_windows/requirements-build.txt` e execute `.\build_windows.bat`. Distribua a pasta inteira `dist/PalcoEmCenaWindows/`.
- **Servidor Windows:** instale `requirements-build.txt` no ambiente principal e execute `.\build_server_windows.bat`. Configure `.env` junto ao executável.
- **Android:** abra `cliente_mobile/` no Android Studio ou execute `.\cliente_mobile\gradlew.bat assembleDebug` com JDK 17+ e Android SDK 35. O build de depuração fica em `cliente_mobile/app/build/outputs/apk/debug/`.

Não inclua `.env`, banco de dados, credenciais, ambiente virtual ou dados de usuários em commits ou pacotes públicos.
