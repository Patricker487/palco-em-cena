(() => {
    const bridge = window.PalcoAndroid;
    if (!bridge) return;
    const sincronizacoes = new Map();
    let proximoIdSincronizacao = 0;

    const chamar = (metodo, serializar = false) => (...argumentos) => {
        const valores = serializar
            ? argumentos.map((valor) => JSON.stringify(valor))
            : argumentos.map((valor) => String(valor ?? ""));
        const resposta = bridge[metodo](...valores);
        return Promise.resolve(JSON.parse(resposta));
    };

    window.__palcoAndroidResolve = (id, resposta) => {
        const concluir = sincronizacoes.get(id);
        if (!concluir) return;
        sincronizacoes.delete(id);
        try {
            concluir.resolve(JSON.parse(resposta));
        } catch (erro) {
            concluir.reject(erro);
        }
    };

    window.pywebview = {
        api: {
            login: chamar("login"),
            restaurar_sessao: chamar("restaurar_sessao"),
            sincronizar: () => new Promise((resolve, reject) => {
                const id = ++proximoIdSincronizacao;
                sincronizacoes.set(id, { resolve, reject });
                try {
                    bridge.sincronizarAsync(id);
                } catch (erro) {
                    sincronizacoes.delete(id);
                    reject(erro);
                }
            }),
            criar_usuario: chamar("criar_usuario", true),
            editar_usuario: (...argumentos) => chamar("editar_usuario")(
                argumentos[0],
                JSON.stringify(argumentos[1])
            ),
            alternar_status_usuario: chamar("alternar_status_usuario"),
            criar_apresentacao: chamar("criar_apresentacao", true),
            criar_avaliacao: (...argumentos) => chamar("criar_avaliacao")(
                argumentos[0],
                JSON.stringify(argumentos[1])
            ),
            publicar_avaliacao: chamar("publicar_avaliacao"),
            logout: chamar("logout")
        }
    };
})();
