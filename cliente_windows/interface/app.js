const formulario = document.getElementById("form-login");
const botaoEntrar = document.getElementById("botao-entrar");
const mensagem = document.getElementById("mensagem-login");
const telaBoasVindas = document.getElementById("tela-boas-vindas");
const telaLogin = document.getElementById("tela-login");
const telaInicial = document.getElementById("tela-inicial");
const botaoSair = document.getElementById("botao-sair");
const botaoSincronizar = document.getElementById("botao-sincronizar");
const acoesCabecalho = document.getElementById("acoes-cabecalho");
const navegacao = document.getElementById("navegacao-principal");

let modoAtual = null;
let sincronizacaoDisponivel = false;
let usuarioAtual = null;
let dadosAtual = { turmas: [], apresentacoes: [], avaliacoes: [], usuarios: [] };
let viewAtual = "inicio";

function criarElemento(tag, classe = "", texto = "") {
    const elemento = document.createElement(tag);
    if (classe) elemento.className = classe;
    if (texto !== "") elemento.textContent = texto;
    return elemento;
}

function formatarData(dataOriginal) {
    if (!dataOriginal) return "Data não informada";
    const data = /^\d{4}-\d{2}-\d{2}$/.test(dataOriginal)
        ? new Date(`${dataOriginal}T12:00:00`)
        : new Date(dataOriginal);
    if (Number.isNaN(data.getTime())) return "Data não informada";
    return data.toLocaleString("pt-BR", {
        dateStyle: "short",
        timeStyle: /^\d{4}-\d{2}-\d{2}$/.test(dataOriginal) ? undefined : "short"
    });
}

function obterNomePerfil(perfil) {
    return {
        admin: "Administrador",
        professor: "Professor",
        aluno: "Aluno"
    }[perfil] || "Usuário";
}

function usuarioEquipe() {
    return usuarioAtual &&
        (usuarioAtual.perfil === "admin" || usuarioAtual.perfil === "professor");
}

function mostrarMensagemLogin(texto, tipo = "erro") {
    mensagem.textContent = texto;
    mensagem.className = `cliente-mensagem ${tipo}`;
}

function limparMensagemLogin() {
    mensagem.textContent = "";
    mensagem.className = "cliente-mensagem";
}

function anunciar(texto) {
    const aviso = document.getElementById("mensagem-conexao");
    if (aviso) {
        aviso.textContent = texto;
    }
}

function criarEstadoVazio(icone, titulo, descricao) {
    const estado = criarElemento("section", "cliente-estado-vazio");
    estado.append(
        criarElemento("span", "cliente-estado-vazio-icone", icone),
        criarElemento("h2", "", titulo),
        criarElemento("p", "muted", descricao)
    );
    return estado;
}

function configurarCardSelecionavel(card, rotulo, abrir) {
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", rotulo);
    card.addEventListener("click", abrir);
    card.addEventListener("keydown", (evento) => {
        if (evento.key === "Enter" || evento.key === " ") {
            evento.preventDefault();
            abrir();
        }
    });
}

function focarDetalhe(detalhe) {
    const titulo = detalhe.querySelector("h1");
    if (titulo) {
        titulo.tabIndex = -1;
        titulo.focus();
    }
}

function focarLista(listaId) {
    const lista = document.getElementById(listaId);
    const primeiroCard = lista.querySelector(".cliente-card-selecionavel");
    if (primeiroCard) {
        primeiroCard.focus();
    }
}

function atualizarEstadoConexao(modo, podeSincronizar = modo === "online") {
    modoAtual = modo;
    sincronizacaoDisponivel = Boolean(podeSincronizar);
    const indicador = document.getElementById("indicador-conexao");
    const texto = document.getElementById("texto-conexao");
    indicador.classList.remove("online", "offline", "erro");

    if (modo === "online") {
        indicador.classList.add("online");
        texto.textContent = "Online";
    } else if (modo === "offline") {
        indicador.classList.add("offline");
        texto.textContent = "Modo offline";
    } else {
        indicador.classList.add("erro");
        texto.textContent = "Sem conexão";
    }

    botaoSincronizar.disabled = !sincronizacaoDisponivel;
}

function atualizarContadores(dados) {
    const turmas = dados.turmas || [];
    const apresentacoes = dados.apresentacoes || [];
    const avaliacoes = dados.avaliacoes || [];

    document.getElementById("total-turmas").textContent = turmas.length;
    document.getElementById("total-apresentacoes").textContent = apresentacoes.length;
    document.getElementById("total-avaliacoes").textContent = avaliacoes.length;
}

function navegarPara(view, fecharDetalhe = true) {
    if (!usuarioAtual) return;

    if (view === "turmas" && usuarioAtual.perfil === "aluno") return;
    if (view === "usuarios" && usuarioAtual.perfil !== "admin") return;

    viewAtual = view;
    document.querySelectorAll(".cliente-view").forEach((section) => {
        section.hidden = section.id !== `view-${view}`;
    });

    navegacao.querySelectorAll(".cliente-nav-item").forEach((item) => {
        item.classList.toggle("ativo", item.dataset.view === view);
        if (item.dataset.view === view) {
            item.setAttribute("aria-current", "page");
        } else {
            item.removeAttribute("aria-current");
        }
    });

    if (fecharDetalhe) {
        document.querySelectorAll(".cliente-detalhe").forEach((detalhe) => {
            detalhe.hidden = true;
        });
        const listaUsuarios = document.getElementById("lista-usuarios");
        const formUsuarios = document.getElementById("form-usuario");
        if (listaUsuarios) listaUsuarios.hidden = view !== "usuarios";
        if (formUsuarios && view !== "usuarios") formUsuarios.hidden = true;
        document.getElementById("lista-turmas").hidden = view === "turmas" ? false : true;
        document.getElementById("lista-apresentacoes").hidden = view === "apresentacoes" ? false : true;
        document.getElementById("lista-avaliacoes").hidden = view === "avaliacoes" ? false : true;
    }

    renderizarDadosDaView(view);
    const viewElement = document.getElementById(`view-${view}`);
    viewElement.setAttribute("aria-label", itemLabel(view));
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function itemLabel(view) {
    return {
        inicio: "Início",
        usuarios: "Usuários",
        turmas: "Turmas",
        apresentacoes: "Apresentações",
        avaliacoes: "Avaliações"
    }[view] || "Conteúdo";
}

function criarAtalho(titulo, descricao, view, icone) {
    const link = criarElemento("a", "dashboard-card cliente-atalho");
    link.href = `#${view}`;
    link.append(
        criarElemento("span", "cliente-atalho-icone", icone),
        criarElemento("h3", "", titulo),
        criarElemento("p", "muted", descricao),
        criarElemento("span", "cliente-atalho-acao", "Acessar →")
    );
    link.addEventListener("click", (evento) => {
        evento.preventDefault();
        navegarPara(view);
    });
    return link;
}

function montarAtalhosPerfil(perfil) {
    const container = document.getElementById("atalhos-perfil");
    container.replaceChildren();

    if (perfil === "admin") {
        container.append(criarAtalho(
            "Usuários",
            "Cadastre contas e gerencie turmas dos alunos.",
            "usuarios",
            "◎"
        ));
    }

    if (perfil !== "aluno") {
        container.append(criarAtalho(
            "Turmas",
            "Consulte os grupos e os participantes.",
            "turmas",
            "♧"
        ));
    }

    container.append(
        criarAtalho(
            "Apresentações",
            perfil === "aluno"
                ? "Consulte as apresentações das quais participa."
                : "Consulte todas as apresentações cadastradas.",
            "apresentacoes",
            "✦"
        ),
        criarAtalho(
            "Avaliações",
            perfil === "aluno"
                ? "Acompanhe suas avaliações publicadas."
                : "Consulte os resultados das avaliações.",
            "avaliacoes",
            "✓"
        )
    );
}

function abrirDetalhe(tipo, listaId, detalheId) {
    document.getElementById(listaId).hidden = true;
    const detalhe = document.getElementById(detalheId);
    detalhe.hidden = false;
    detalhe.dataset.tipo = tipo;
    detalhe.setAttribute("role", "region");
    detalhe.setAttribute("aria-label", detalhe.querySelector("h1")?.textContent || "Detalhes");
    focarDetalhe(detalhe);
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function fecharDetalhe(tipo, listaId, detalheId) {
    document.getElementById(detalheId).hidden = true;
    document.getElementById(listaId).hidden = false;
    focarLista(listaId);
}

function criarBotaoVoltar(texto, acao) {
    const botao = criarElemento("button", "button button-secondary cliente-voltar", texto);
    botao.type = "button";
    botao.addEventListener("click", acao);
    return botao;
}

function mostrarMensagemFormulario(elementoId, texto, tipo = "erro") {
    const elemento = document.getElementById(elementoId);
    if (!elemento) return;
    elemento.textContent = texto;
    elemento.className = `cliente-mensagem ${tipo}`;
}

function limparMensagemFormulario(elementoId) {
    mostrarMensagemFormulario(elementoId, "");
}

function preencherTurmasUsuario(turmas) {
    const select = document.getElementById("usuario-turma");
    if (!select) return;

    const turmaAtual = select.value;
    select.replaceChildren();
    select.append(criarElemento("option", "", "Selecione uma turma"));
    select.firstElementChild.value = "";

    (turmas || []).forEach((turma) => {
        const option = criarElemento("option", "", turma.nome);
        option.value = turma.id;
        select.append(option);
    });

    if ([...(select.options)].some((option) => option.value === turmaAtual)) {
        select.value = turmaAtual;
    }
}

function preencherParticipantes(turmas) {
    const select = document.getElementById("apresentacao-participantes");
    if (!select) return;

    const selecionados = new Set(
        Array.from(select.selectedOptions).map((option) => option.value)
    );
    const alunos = new Map();

    (turmas || []).forEach((turma) => {
        (turma.alunos || []).forEach((aluno) => {
            alunos.set(String(aluno.id), aluno);
        });
    });

    select.replaceChildren();
    alunos.forEach((aluno, id) => {
        const option = criarElemento("option", "", aluno.nome);
        option.value = id;
        if (selecionados.has(id)) option.selected = true;
        select.append(option);
    });
}

function mostrarUsuarios(usuarios) {
    const lista = document.getElementById("lista-usuarios");
    if (!lista) return;

    lista.replaceChildren();
    if (!usuarios || usuarios.length === 0) {
        lista.append(criarEstadoVazio(
            "◎",
            "Nenhum usuário encontrado",
            "Cadastre o primeiro usuário para começar."
        ));
        return;
    }

    usuarios.forEach((usuario) => {
        const card = criarElemento("article", "cliente-usuario-card");
        const inicial = (usuario.nome || "?").trim().charAt(0).toUpperCase();
        card.append(
            criarElemento("span", "cliente-avatar", inicial),
            criarElemento("div", "", ""),
            criarElemento("div", "cliente-usuario-acoes", "")
        );

        card.children[1].append(
            criarElemento("strong", "", usuario.nome),
            criarElemento("span", "muted", usuario.email),
            criarElemento("span", "tag", `${obterNomePerfil(usuario.perfil)}${usuario.turma ? ` · ${usuario.turma}` : ""}`)
        );

        const status = criarElemento(
            "span",
            `tag ${usuario.ativo ? "tag-success" : "tag-inativo"}`,
            usuario.ativo ? "Ativo" : "Inativo"
        );
        card.children[1].append(status);

        const editar = criarElemento("button", "button button-secondary", "Editar");
        editar.type = "button";
        editar.addEventListener("click", () => abrirFormularioUsuario(usuario));

        const alternar = criarElemento(
            "button",
            `button ${usuario.ativo ? "button-quiet" : "button-primary"}`,
            usuario.ativo ? "Desativar" : "Ativar"
        );
        alternar.type = "button";
        alternar.addEventListener("click", () => alternarUsuario(usuario));

        card.children[2].append(editar, alternar);
        lista.append(card);
    });
}

function abrirFormularioUsuario(usuario = null) {
    if (modoAtual !== "online") {
        anunciar("A administração de usuários não está disponível no modo offline.");
        return;
    }

    const form = document.getElementById("form-usuario");
    form.hidden = false;
    document.getElementById("lista-usuarios").hidden = true;
    document.getElementById("usuario-id").value = usuario?.id || "";
    document.getElementById("usuario-nome").value = usuario?.nome || "";
    document.getElementById("usuario-email").value = usuario?.email || "";
    const perfilSelect = document.getElementById("usuario-perfil");
    perfilSelect.querySelectorAll("option[data-administrador='true']").forEach((option) => option.remove());
    if (usuario?.perfil === "admin") {
        const adminOption = criarElemento("option", "", "Administrador");
        adminOption.value = "admin";
        adminOption.dataset.administrador = "true";
        perfilSelect.append(adminOption);
    }
    perfilSelect.value = usuario?.perfil || "";
    document.getElementById("usuario-turma").value = usuario?.turma_id || "";

    const senha = document.getElementById("usuario-senha");
    senha.value = "";
    senha.required = !usuario;
    document.getElementById("usuario-senha-label").textContent =
        usuario ? "Nova senha (opcional)" : "Senha inicial";
    document.getElementById("usuario-senha-hint").textContent =
        usuario ? "Deixe em branco para manter a senha atual." : "Mínimo de 8 caracteres.";

    atualizarCampoTurmaUsuario();
    limparMensagemFormulario("mensagem-formulario-usuario");
    document.getElementById("usuario-nome").focus();
}

function fecharFormularioUsuario() {
    document.getElementById("form-usuario").hidden = true;
    document.getElementById("lista-usuarios").hidden = false;
    document.getElementById("form-usuario").reset();
    limparMensagemFormulario("mensagem-formulario-usuario");
}

function atualizarCampoTurmaUsuario() {
    const perfil = document.getElementById("usuario-perfil").value;
    const grupo = document.getElementById("grupo-turma-usuario");
    const turma = document.getElementById("usuario-turma");
    grupo.hidden = perfil !== "aluno";
    turma.required = perfil === "aluno";
}

async function atualizarDadosAposEscrita(mensagem = "") {
    if (!window.pywebview?.api) return;
    const resultado = await window.pywebview.api.sincronizar();
    mostrarSincronizacao(resultado);
    if (mensagem) anunciar(mensagem);
}

function mostrarTurmas(turmas) {
    const lista = document.getElementById("lista-turmas");
    lista.replaceChildren();

    if (usuarioAtual?.perfil === "aluno") {
        lista.hidden = true;
        return;
    }

    if (!turmas || turmas.length === 0) {
        lista.append(criarEstadoVazio(
            "♧",
            "Nenhuma turma encontrada",
            "As turmas cadastradas aparecerão nesta tela."
        ));
        return;
    }

    turmas.forEach((turma) => {
        const card = criarElemento("article", "cliente-turma-card cliente-card-selecionavel");
        card.append(
            criarElemento("span", "class-label", "TURMA"),
            criarElemento("h3", "", turma.nome || "Turma sem nome"),
            criarElemento("p", "muted", `${turma.total_alunos ?? turma.alunos?.length ?? 0} alunos ativos`)
        );

        const abrir = () => mostrarDetalheTurma(turma);
        configurarCardSelecionavel(card, `Abrir detalhes da turma ${turma.nome}`, abrir);
        lista.append(card);
    });
}

function mostrarDetalheTurma(turma) {
    const detalhe = document.getElementById("detalhe-turma");
    detalhe.replaceChildren();

    const titulo = criarElemento("span", "eyebrow", "INTEGRANTES DA TURMA");
    const nome = criarElemento("h1", "", turma.nome || "Turma");
    const quantidade = turma.alunos?.length ?? turma.total_alunos ?? 0;
    const contador = criarElemento("span", "tag", `${quantidade} ${quantidade === 1 ? "integrante" : "integrantes"}`);
    const cabecalho = criarElemento("div", "cliente-detalhe-cabecalho");
    cabecalho.append(
        criarBotaoVoltar("← Voltar para turmas", () => fecharDetalhe("turma", "lista-turmas", "detalhe-turma")),
        criarElemento("div", "", ""),
        contador
    );
    cabecalho.firstElementChild.nextElementSibling.append(titulo, nome);

    detalhe.append(cabecalho);

    const alunos = turma.alunos || [];
    if (alunos.length === 0) {
        detalhe.append(criarEstadoVazio(
            "♧",
            "Esta turma ainda não tem alunos",
            "O administrador pode matricular alunos pelo gerenciamento de usuários."
        ));
    } else {
        const lista = criarElemento("div", "cliente-participantes");
        alunos.forEach((aluno) => {
            const item = criarElemento("article", "cliente-participante");
            const inicial = (aluno.nome || "?").trim().charAt(0).toUpperCase();
            item.append(
                criarElemento("span", "cliente-avatar", inicial),
                criarElemento("div", "", ""),
                criarElemento("span", "tag", "Ativo")
            );
            item.children[1].append(
                criarElemento("strong", "", aluno.nome || "Aluno"),
                criarElemento("span", "muted", aluno.email || "")
            );
            lista.append(item);
        });
        detalhe.append(lista);
    }

    abrirDetalhe("turma", "lista-turmas", "detalhe-turma");
}

function mostrarApresentacoes(apresentacoes) {
    const lista = document.getElementById("lista-apresentacoes");
    lista.replaceChildren();

    if (!apresentacoes || apresentacoes.length === 0) {
        lista.append(criarEstadoVazio(
            "✦",
            "Nenhuma apresentação encontrada",
            usuarioAtual?.perfil === "aluno"
                ? "Você ainda não participa de nenhuma apresentação."
                : "Quando uma apresentação for cadastrada, ela aparecerá nesta tela."
        ));
        return;
    }

    apresentacoes.forEach((apresentacao) => {
        const participantes = apresentacao.participantes || [];
        const card = criarElemento("article", "cliente-apresentacao-card cliente-card-selecionavel");
        card.append(
            criarElemento("span", "eyebrow", formatarData(apresentacao.data)),
            criarElemento("h3", "", apresentacao.titulo || "Apresentação sem título"),
            criarElemento("p", "cliente-item-descricao", apresentacao.descricao || "Sem descrição."),
            criarElemento("span", "tag", `${participantes.length} participantes`)
        );
        const abrir = () => mostrarDetalheApresentacao(apresentacao);
        configurarCardSelecionavel(card, `Abrir apresentação ${apresentacao.titulo}`, abrir);
        lista.append(card);
    });
}

function criarBotaoAvaliar(apresentacao) {
    const wrapper = criarElemento("div", "cliente-acoes-detalhe");
    const botao = criarElemento("button", "button button-primary", "Avaliar apresentação");
    botao.type = "button";
    botao.addEventListener("click", () => mostrarFormularioAvaliacao(apresentacao, wrapper));
    wrapper.append(botao);
    return wrapper;
}

function mostrarFormularioAvaliacao(apresentacao, wrapper) {
    if (modoAtual !== "online") {
        anunciar("A criação de avaliações não está disponível no modo offline.");
        return;
    }

    const form = criarElemento("form", "cliente-formulario");
    form.innerHTML = `
        <div class="cliente-form-grid">
            <div class="form-group">
                <label for="avaliacao-tipo">Tipo</label>
                <select id="avaliacao-tipo" required>
                    <option value="coletiva">Avaliação coletiva</option>
                    <option value="individual">Avaliação individual</option>
                </select>
            </div>
            <div class="form-group" id="grupo-aluno-avaliacao" hidden>
                <label for="avaliacao-aluno">Aluno participante</label>
                <select id="avaliacao-aluno"></select>
            </div>
        </div>
    `;

    const participantes = apresentacao.participantes || [];
    const alunoSelect = form.querySelector("#avaliacao-aluno");
    participantes.forEach((aluno) => {
        const option = criarElemento("option", "", aluno.nome);
        option.value = aluno.id;
        alunoSelect.append(option);
    });

    const tipo = form.querySelector("#avaliacao-tipo");
    const grupoAluno = form.querySelector("#grupo-aluno-avaliacao");
    tipo.addEventListener("change", () => {
        const individual = tipo.value === "individual";
        grupoAluno.hidden = !individual;
        alunoSelect.required = individual;
    });

    const criterios = [
        ["interpretacao", "Interpretação"],
        ["expressao_corporal", "Expressão corporal"],
        ["diccao", "Dicção"],
        ["criatividade", "Criatividade"],
        ["presenca_palco", "Presença de palco"]
    ];

    criterios.forEach(([chave, rotulo]) => {
        const grupo = criarElemento("div", "form-group");
        const label = criarElemento("label", "", `${rotulo} (1 a 10)`);
        label.htmlFor = `nota-${chave}`;
        const input = criarElemento("input");
        input.id = `nota-${chave}`;
        input.type = "number";
        input.min = "1";
        input.max = "10";
        input.required = true;
        grupo.append(label, input);
        form.append(grupo);
    });

    const observacoes = criarElemento("div", "form-group");
    const observacoesLabel = criarElemento("label", "", "Observações");
    observacoesLabel.htmlFor = "avaliacao-observacoes";
    const textarea = criarElemento("textarea");
    textarea.id = "avaliacao-observacoes";
    textarea.rows = 4;
    observacoes.append(observacoesLabel, textarea);
    form.append(observacoes);

    const mensagem = criarElemento("div", "cliente-mensagem");
    mensagem.id = "mensagem-formulario-avaliacao";
    mensagem.setAttribute("role", "alert");

    const acoes = criarElemento("div", "form-actions");
    const cancelar = criarElemento("button", "button button-quiet", "Cancelar");
    cancelar.type = "button";
    cancelar.addEventListener("click", () => form.remove());
    const salvar = criarElemento("button", "button button-primary", "Salvar rascunho");
    salvar.type = "submit";
    acoes.append(cancelar, salvar);
    form.append(mensagem, acoes);

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        const notas = {};
        for (const [chave] of criterios) {
            notas[chave] = Number(document.getElementById(`nota-${chave}`).value);
        }

        const dados = {
            tipo: tipo.value,
            aluno_id: tipo.value === "individual" ? Number(alunoSelect.value) : null,
            observacoes: textarea.value.trim(),
            notas
        };

        salvar.disabled = true;
        salvar.textContent = "Salvando...";
        try {
            const resultado = await window.pywebview.api.criar_avaliacao(
                apresentacao.id,
                dados
            );
            if (!resultado.sucesso) {
                mostrarMensagemFormulario(
                    "mensagem-formulario-avaliacao",
                    resultado.erro || "Não foi possível criar a avaliação."
                );
                return;
            }
            await atualizarDadosAposEscrita(resultado.mensagem);
            form.remove();
        } catch (erro) {
            mostrarMensagemFormulario(
                "mensagem-formulario-avaliacao",
                erro.message || "Erro ao salvar a avaliação."
            );
        } finally {
            salvar.disabled = false;
            salvar.textContent = "Salvar rascunho";
        }
    });

    const formularioExistente = wrapper.querySelector("form");
    if (formularioExistente) formularioExistente.remove();
    wrapper.append(form);
    form.querySelector("select").focus();
}

function mostrarDetalheApresentacao(apresentacao) {
    const detalhe = document.getElementById("detalhe-apresentacao");
    detalhe.replaceChildren();

    const cabecalho = criarElemento("div", "cliente-detalhe-cabecalho");
    const tituloArea = criarElemento("div");
    tituloArea.append(
        criarElemento("span", "eyebrow", formatarData(apresentacao.data)),
        criarElemento("h1", "", apresentacao.titulo || "Apresentação")
    );
    cabecalho.append(
        criarBotaoVoltar("← Voltar para apresentações", () =>
            fecharDetalhe("apresentacao", "lista-apresentacoes", "detalhe-apresentacao")
        ),
        tituloArea
    );
    detalhe.append(cabecalho);

    detalhe.append(criarElemento("p", "cliente-detalhe-descricao",
        apresentacao.descricao || "Sem descrição informada."));

    const participantes = apresentacao.participantes || [];
    detalhe.append(criarElemento("h2", "", "Participantes"));
    if (participantes.length === 0) {
        detalhe.append(criarEstadoVazio(
            "♟",
            "Nenhum participante informado",
            "Esta apresentação ainda não possui participantes vinculados."
        ));
    } else {
        const lista = criarElemento("div", "cliente-participantes");
        participantes.forEach((participante) => {
            const item = criarElemento("article", "cliente-participante");
            item.append(
                criarElemento("span", "cliente-avatar", (participante.nome || "?").charAt(0).toUpperCase()),
                criarElemento("div", "", ""),
                criarElemento("span", "tag", "Participante")
            );
            item.children[1].append(criarElemento("strong", "", participante.nome || "Participante"));
            lista.append(item);
        });
        detalhe.append(lista);
    }

    if (usuarioEquipe()) {
        detalhe.append(criarBotaoAvaliar(apresentacao));
    }

    abrirDetalhe("apresentacao", "lista-apresentacoes", "detalhe-apresentacao");
}

function mostrarAvaliacoes(avaliacoes) {
    const lista = document.getElementById("lista-avaliacoes");
    lista.replaceChildren();

    if (!avaliacoes || avaliacoes.length === 0) {
        lista.append(criarEstadoVazio(
            "✓",
            "Nenhuma avaliação encontrada",
            usuarioAtual?.perfil === "aluno"
                ? "Suas avaliações publicadas aparecerão nesta tela."
                : "As avaliações publicadas ou em rascunho aparecerão nesta tela."
        ));
        return;
    }

    avaliacoes.forEach((avaliacao) => {
        const notas = avaliacao.notas || [];
        const card = criarElemento("article", "cliente-avaliacao-card cliente-card-selecionavel");
        const tipo = avaliacao.tipo === "coletiva" ? "Avaliação coletiva" : "Avaliação individual";
        card.append(
            criarElemento("span", "tag", tipo),
            criarElemento("h3", "", avaliacao.apresentacao || `Avaliação ${avaliacao.id}`),
            criarElemento("p", "muted", formatarData(avaliacao.criada_em)),
            criarElemento("span", "cliente-avaliacao-notas", `${notas.length} critérios avaliados`)
        );
        const abrir = () => mostrarDetalheAvaliacao(avaliacao);
        configurarCardSelecionavel(card, `Abrir avaliação ${avaliacao.apresentacao || avaliacao.id}`, abrir);
        lista.append(card);
    });
}

function mostrarDetalheAvaliacao(avaliacao) {
    const detalhe = document.getElementById("detalhe-avaliacao");
    detalhe.replaceChildren();

    const cabecalho = criarElemento("div", "cliente-detalhe-cabecalho");
    const tituloArea = criarElemento("div");
    const tipo = avaliacao.tipo === "coletiva" ? "Avaliação coletiva" : "Avaliação individual";
    tituloArea.append(
        criarElemento("span", "eyebrow", tipo),
        criarElemento("h1", "", avaliacao.apresentacao || `Avaliação ${avaliacao.id}`)
    );
    if (usuarioEquipe()) {
        tituloArea.append(criarElemento(
            "span",
            `tag ${avaliacao.publicada ? "tag-success" : "tag-inativo"}`,
            avaliacao.publicada ? "Publicada" : "Rascunho"
        ));
    }
    cabecalho.append(
        criarBotaoVoltar("← Voltar para avaliações", () =>
            fecharDetalhe("avaliacao", "lista-avaliacoes", "detalhe-avaliacao")
        ),
        tituloArea
    );
    detalhe.append(cabecalho);

    const notas = avaliacao.notas || [];
    if (notas.length > 0) {
        const media = notas.reduce((total, nota) => total + nota.pontuacao, 0) / notas.length;
        const resumo = criarElemento("div", "cliente-avaliacao-resumo");
        resumo.append(
            criarElemento("div", "", ""),
            criarElemento("strong", "", `${media.toFixed(1)}/10`)
        );
        resumo.firstElementChild.append(
            criarElemento("strong", "", "Média geral"),
            criarElemento("span", "muted", "Desempenho nos critérios avaliados")
        );
        detalhe.append(resumo);

        const criterios = criarElemento("div", "cliente-criterios");
        notas.forEach((nota) => {
            const criterio = criarElemento("div", "cliente-criterio");
            const linha = criarElemento("div", "cliente-criterio-cabecalho");
            linha.append(
                criarElemento("strong", "", nota.nome_criterio || nota.criterio),
                criarElemento("span", "", `${nota.pontuacao}/10`)
            );
            const barra = criarElemento("div", "cliente-score-track");
            const preenchimento = criarElemento("div", "cliente-score-fill");
            preenchimento.style.width = `${nota.pontuacao * 10}%`;
            barra.append(preenchimento);
            criterio.append(linha, barra);
            criterios.append(criterio);
        });
        detalhe.append(criarElemento("h2", "", "Critérios de avaliação"), criterios);
    }

    if (avaliacao.observacoes) {
        const observacoes = criarElemento("section", "cliente-observacoes");
        observacoes.append(
            criarElemento("h2", "", "Observações do professor"),
            criarElemento("p", "muted", avaliacao.observacoes)
        );
        detalhe.append(observacoes);
    }

    if (usuarioEquipe() && !avaliacao.publicada) {
        const acoes = criarElemento("div", "cliente-acoes-detalhe");
        const publicar = criarElemento("button", "button button-primary", "Publicar avaliação");
        publicar.type = "button";
        publicar.addEventListener("click", async () => {
            if (modoAtual !== "online") {
                anunciar("A publicação não está disponível no modo offline.");
                return;
            }
            publicar.disabled = true;
            publicar.textContent = "Publicando...";
            try {
                const resultado = await window.pywebview.api.publicar_avaliacao(avaliacao.id);
                if (!resultado.sucesso) {
                    anunciar(resultado.erro || "Não foi possível publicar a avaliação.");
                    return;
                }
                await atualizarDadosAposEscrita(resultado.mensagem);
                navegarPara("avaliacoes");
            } catch (erro) {
                anunciar(erro.message || "Erro ao publicar a avaliação.");
            } finally {
                publicar.disabled = false;
                publicar.textContent = "Publicar avaliação";
            }
        });
        acoes.append(publicar);
        detalhe.append(acoes);
    }

    abrirDetalhe("avaliacao", "lista-avaliacoes", "detalhe-avaliacao");
}

function mostrarDataSincronizacao(data) {
    const elemento = document.getElementById("ultima-sincronizacao");
    elemento.textContent = data
        ? `Última atualização: ${formatarData(data)}`
        : "Ainda não existe uma sincronização registrada.";
}

function renderizarDadosDaView(view) {
    if (view === "usuarios") {
        mostrarUsuarios(dadosAtual.usuarios || []);
        preencherTurmasUsuario(dadosAtual.turmas || []);
    } else if (view === "turmas") {
        mostrarTurmas(dadosAtual.turmas || []);
    } else if (view === "apresentacoes") {
        mostrarApresentacoes(dadosAtual.apresentacoes || []);
        preencherParticipantes(dadosAtual.turmas || []);
    } else if (view === "avaliacoes") {
        mostrarAvaliacoes(dadosAtual.avaliacoes || []);
    }
}

function mostrarSincronizacao(resultado) {
    const aviso = document.getElementById("mensagem-conexao");
    aviso.className = "cliente-mensagem-conexao";

    if (!resultado) {
        atualizarEstadoConexao("erro");
        aviso.textContent = "Não foi possível carregar os dados.";
        aviso.classList.add("erro");
        atualizarContadores({});
        dadosAtual = { turmas: [], apresentacoes: [], avaliacoes: [], usuarios: [] };
        renderizarDadosDaView(viewAtual);
        return;
    }

    if (!resultado.sucesso) {
        atualizarEstadoConexao("erro", resultado.pode_sincronizar);
        aviso.textContent = resultado.erro || "Não foi possível carregar os dados.";
        aviso.classList.add("erro");
        atualizarContadores({});
        dadosAtual = { turmas: [], apresentacoes: [], avaliacoes: [], usuarios: [] };
        renderizarDadosDaView(viewAtual);
        mostrarDataSincronizacao(null);
        return;
    }

    dadosAtual = resultado.dados || {
        turmas: [],
        apresentacoes: [],
        avaliacoes: [],
        usuarios: []
    };
    atualizarEstadoConexao(
        resultado.modo,
        resultado.pode_sincronizar === undefined
            ? resultado.modo === "online"
            : resultado.pode_sincronizar
    );
    atualizarContadores(dadosAtual);
    renderizarDadosDaView(viewAtual);
    if (resultado.modo === "offline") {
        aviso.textContent =
            resultado.aviso || "Você está utilizando os dados da última sincronização.";
        aviso.classList.add("offline");
    } else {
        aviso.textContent = "Dados atualizados com sucesso.";
        aviso.classList.add("online");
    }
    mostrarDataSincronizacao(resultado.sincronizado_em);
}

function configurarNavegacaoPerfil(perfil) {
    navegacao.hidden = false;
    navegacao.querySelectorAll("[data-perfil='equipe']").forEach((item) => {
        item.hidden = perfil === "aluno";
    });
    navegacao.querySelectorAll("[data-perfil='admin']").forEach((item) => {
        item.hidden = perfil !== "admin";
    });

    const botaoNova = document.getElementById("botao-nova-apresentacao");
    if (botaoNova) {
        botaoNova.hidden = perfil === "aluno";
    }
}

function abrirPainel(resultado) {
    usuarioAtual = resultado.usuario;
    const perfil = usuarioAtual.perfil;
    document.getElementById("nome-usuario").textContent = `Olá, ${usuarioAtual.nome || "Usuário"}.`;
    document.getElementById("perfil-usuario").textContent =
        `${obterNomePerfil(perfil)} · Bem-vindo ao Palco em Cena.`;

    montarAtalhosPerfil(perfil);
    configurarNavegacaoPerfil(perfil);
    telaBoasVindas.hidden = true;
    telaLogin.hidden = true;
    telaInicial.hidden = false;
    acoesCabecalho.hidden = false;
    mostrarSincronizacao(resultado.sincronizacao);
    navegarPara("inicio");
}

document.getElementById("botao-abrir-login").addEventListener("click", () => {
    telaBoasVindas.hidden = true;
    telaLogin.hidden = false;
    limparMensagemLogin();
    document.getElementById("email").focus();
});

document.getElementById("botao-voltar-inicial").addEventListener("click", () => {
    telaLogin.hidden = true;
    telaBoasVindas.hidden = false;
    limparMensagemLogin();
    document.getElementById("botao-abrir-login").focus();
});

formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    limparMensagemLogin();
    const email = document.getElementById("email").value.trim();
    const senha = document.getElementById("senha").value;
    botaoEntrar.disabled = true;
    botaoEntrar.setAttribute("aria-busy", "true");
    botaoEntrar.textContent = "Entrando...";

    try {
        if (!window.pywebview || !window.pywebview.api) {
            throw new Error("A comunicação com o aplicativo ainda não está disponível.");
        }
        const resultado = await window.pywebview.api.login(email, senha);
        if (!resultado.sucesso) {
            mostrarMensagemLogin(resultado.erro || "Não foi possível entrar.");
            return;
        }
        formulario.reset();
        abrirPainel(resultado);
    } catch (erro) {
        mostrarMensagemLogin(erro.message || "Erro ao realizar login.");
    } finally {
        botaoEntrar.disabled = false;
        botaoEntrar.setAttribute("aria-busy", "false");
        botaoEntrar.textContent = "Entrar";
    }
});

navegacao.addEventListener("click", (evento) => {
    const item = evento.target.closest(".cliente-nav-item");
    if (item) navegarPara(item.dataset.view);
});

document.getElementById("marca-inicio").addEventListener("click", (evento) => {
    evento.preventDefault();
    if (usuarioAtual) navegarPara("inicio");
});

document.querySelectorAll("[data-back-view]").forEach((botao) => {
    botao.addEventListener("click", () => navegarPara(botao.dataset.backView));
});

async function alternarUsuario(usuario) {
    if (modoAtual !== "online") {
        anunciar("A alteração de usuários não está disponível no modo offline.");
        return;
    }

    const acao = usuario.ativo ? "desativar" : "ativar";
    if (!window.confirm(`Deseja ${acao} a conta de ${usuario.nome}?`)) return;

    try {
        const resultado = await window.pywebview.api.alternar_status_usuario(usuario.id);
        if (!resultado.sucesso) {
            anunciar(resultado.erro || "Não foi possível alterar o status do usuário.");
            return;
        }
        await atualizarDadosAposEscrita(resultado.mensagem);
    } catch (erro) {
        anunciar(erro.message || "Erro ao alterar o status do usuário.");
    }
}

document.getElementById("botao-novo-usuario").addEventListener("click", () => {
    abrirFormularioUsuario();
});

document.getElementById("cancelar-usuario").addEventListener("click", fecharFormularioUsuario);
document.getElementById("usuario-perfil").addEventListener("change", atualizarCampoTurmaUsuario);

document.getElementById("form-usuario").addEventListener("submit", async (evento) => {
    evento.preventDefault();

    if (modoAtual !== "online") {
        mostrarMensagemFormulario(
            "mensagem-formulario-usuario",
            "A administração de usuários não está disponível no modo offline."
        );
        return;
    }

    const usuarioId = document.getElementById("usuario-id").value;
    const dados = {
        nome: document.getElementById("usuario-nome").value.trim(),
        email: document.getElementById("usuario-email").value.trim(),
        perfil: document.getElementById("usuario-perfil").value,
        turma_id: document.getElementById("usuario-turma").value || null,
        senha: document.getElementById("usuario-senha").value || null
    };

    const botaoSalvar = document.getElementById("salvar-usuario");
    botaoSalvar.disabled = true;
    botaoSalvar.textContent = "Salvando...";

    try {
        const resultado = usuarioId
            ? await window.pywebview.api.editar_usuario(Number(usuarioId), dados)
            : await window.pywebview.api.criar_usuario(dados);

        if (!resultado.sucesso) {
            mostrarMensagemFormulario(
                "mensagem-formulario-usuario",
                resultado.erro || "Não foi possível salvar o usuário."
            );
            return;
        }

        fecharFormularioUsuario();
        await atualizarDadosAposEscrita(resultado.mensagem);
    } catch (erro) {
        mostrarMensagemFormulario(
            "mensagem-formulario-usuario",
            erro.message || "Erro ao salvar o usuário."
        );
    } finally {
        botaoSalvar.disabled = false;
        botaoSalvar.textContent = "Salvar usuário";
    }
});

document.getElementById("botao-nova-apresentacao").addEventListener("click", () => {
    if (modoAtual !== "online") {
        anunciar("O cadastro de apresentações não está disponível no modo offline.");
        return;
    }
    document.getElementById("form-apresentacao").hidden = false;
    document.getElementById("lista-apresentacoes").hidden = true;
    limparMensagemFormulario("mensagem-formulario-apresentacao");
    document.getElementById("apresentacao-titulo").focus();
});

document.getElementById("cancelar-apresentacao").addEventListener("click", () => {
    document.getElementById("form-apresentacao").hidden = true;
    document.getElementById("lista-apresentacoes").hidden = false;
    document.getElementById("form-apresentacao").reset();
    limparMensagemFormulario("mensagem-formulario-apresentacao");
});

document.getElementById("form-apresentacao").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (modoAtual !== "online") {
        mostrarMensagemFormulario(
            "mensagem-formulario-apresentacao",
            "O cadastro não está disponível no modo offline."
        );
        return;
    }

    const participantes = Array.from(
        document.getElementById("apresentacao-participantes").selectedOptions
    ).map((option) => Number(option.value));

    const dados = {
        titulo: document.getElementById("apresentacao-titulo").value.trim(),
        data: document.getElementById("apresentacao-data").value,
        descricao: document.getElementById("apresentacao-descricao").value.trim(),
        participantes
    };

    const botaoSalvar = document.getElementById("salvar-apresentacao");
    botaoSalvar.disabled = true;
    botaoSalvar.textContent = "Cadastrando...";

    try {
        const resultado = await window.pywebview.api.criar_apresentacao(dados);
        if (!resultado.sucesso) {
            mostrarMensagemFormulario(
                "mensagem-formulario-apresentacao",
                resultado.erro || "Não foi possível cadastrar a apresentação."
            );
            return;
        }

        document.getElementById("form-apresentacao").hidden = true;
        document.getElementById("lista-apresentacoes").hidden = false;
        document.getElementById("form-apresentacao").reset();
        await atualizarDadosAposEscrita(resultado.mensagem);
    } catch (erro) {
        mostrarMensagemFormulario(
            "mensagem-formulario-apresentacao",
            erro.message || "Erro ao cadastrar a apresentação."
        );
    } finally {
        botaoSalvar.disabled = false;
        botaoSalvar.textContent = "Cadastrar apresentação";
    }
});

botaoSincronizar.addEventListener("click", async () => {
    if (!sincronizacaoDisponivel) return;
    botaoSincronizar.disabled = true;
    botaoSincronizar.setAttribute("aria-busy", "true");
    botaoSincronizar.textContent = "Sincronizando...";
    anunciar("Atualizando dados com o servidor...");
    try {
        const resultado = await window.pywebview.api.sincronizar();
        mostrarSincronizacao(resultado);
    } catch (erro) {
        document.getElementById("mensagem-conexao").textContent =
            erro.message || "Erro ao sincronizar os dados.";
    } finally {
        botaoSincronizar.textContent = "↻ Sincronizar";
        botaoSincronizar.setAttribute("aria-busy", "false");
        botaoSincronizar.disabled = !sincronizacaoDisponivel;
    }
});

botaoSair.addEventListener("click", async () => {
    try {
        const resultado = await window.pywebview.api.logout();
        if (!resultado.sucesso) {
            anunciar(resultado.erro || "Não foi possível encerrar a sessão.");
            return;
        }
    } catch (erro) {
        console.error("Erro ao sair:", erro);
        anunciar(erro.message || "Não foi possível encerrar a sessão.");
        return;
    }

    usuarioAtual = null;
    modoAtual = null;
    dadosAtual = { turmas: [], apresentacoes: [], avaliacoes: [], usuarios: [] };
    telaInicial.hidden = true;
    telaLogin.hidden = true;
    telaBoasVindas.hidden = false;
    acoesCabecalho.hidden = true;
    navegacao.hidden = true;
    formulario.reset();
    limparMensagemLogin();
    document.getElementById("mensagem-inicial").textContent = "";
    atualizarEstadoConexao(null);
    mostrarDataSincronizacao(null);
    document.getElementById("mensagem-conexao").textContent = "";
    window.scrollTo({ top: 0, behavior: "smooth" });
});

let restauracaoIniciada = false;

async function restaurarSessaoSalva() {
    if (restauracaoIniciada || !window.pywebview?.api?.restaurar_sessao) return;
    restauracaoIniciada = true;

    try {
        const resultado = await window.pywebview.api.restaurar_sessao();
        if (resultado.autenticado) {
            abrirPainel(resultado);
            if (resultado.sincronizacao?.pode_sincronizar) {
                void sincronizarAposRestaurarPainel();
            }
        } else if (resultado.erro) {
            document.getElementById("mensagem-inicial").textContent = resultado.erro;
        }
    } catch (erro) {
        document.getElementById("mensagem-inicial").textContent =
            erro.message || "Não foi possível restaurar a sessão.";
    }
}

async function sincronizarAposRestaurarPainel() {
    botaoSincronizar.disabled = true;
    botaoSincronizar.setAttribute("aria-busy", "true");
    botaoSincronizar.textContent = "Sincronizando...";
    anunciar("Sessão restaurada. Atualizando os dados...");

    try {
        const resultado = await window.pywebview.api.sincronizar();
        mostrarSincronizacao(resultado);
    } catch (erro) {
        anunciar(erro.message || "Não foi possível atualizar os dados.");
    } finally {
        botaoSincronizar.textContent = "↻ Sincronizar";
        botaoSincronizar.setAttribute("aria-busy", "false");
        botaoSincronizar.disabled = !sincronizacaoDisponivel;
    }
}

if (window.pywebview?.api) {
    void restaurarSessaoSalva();
} else {
    window.addEventListener("pywebviewready", restaurarSessaoSalva, { once: true });
}
