(() => {
    const bridge = window.PalcoAndroid;
    if (!bridge) return;

    const chamar = (metodo, serializar = false) => (...argumentos) => {
        const valores = serializar
            ? argumentos.map((valor) => JSON.stringify(valor))
            : argumentos.map((valor) => String(valor ?? ""));
        const resposta = bridge[metodo](...valores);
        return Promise.resolve(JSON.parse(resposta));
    };

    window.pywebview = {
        api: {
            login: chamar("login"),
            sincronizar: chamar("sincronizar"),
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
