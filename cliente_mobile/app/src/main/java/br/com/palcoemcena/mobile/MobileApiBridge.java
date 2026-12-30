package br.com.palcoemcena.mobile;

import android.content.Context;
import android.webkit.JavascriptInterface;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.RejectedExecutionException;

final class MobileApiBridge {
    interface Callback {
        void onResult(int requestId, String result);
    }

    private final ApiClient api = new ApiClient();
    private final SecureStore store;
    private final LanServerDiscovery discovery;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Callback callback;

    private String apiUrl;
    private String token;
    private JSONObject user;

    MobileApiBridge(Context context, Callback callback) {
        store = new SecureStore(context);
        discovery = new LanServerDiscovery(context);
        this.callback = callback;
    }

    @JavascriptInterface
    public synchronized String login(String email, String password) {
        String normalizedEmail = email == null
                ? ""
                : email.trim().toLowerCase(Locale.ROOT);
        if (normalizedEmail.isEmpty() || password == null || password.isEmpty()) {
            return failure("Informe o e-mail e a senha.");
        }

        try {
            apiUrl = discovery.findServer();
            api.checkStatus(apiUrl);
        } catch (IOException error) {
            return loginOffline(normalizedEmail, password, error.getMessage());
        } catch (JSONException error) {
            return failure("O servidor encontrado retornou uma resposta inválida.");
        }

        final JSONObject login;
        try {
            login = api.login(apiUrl, normalizedEmail, password);
        } catch (ApiClient.ApiException error) {
            return failure(error.getMessage());
        } catch (IOException error) {
            return loginOffline(normalizedEmail, password, error.getMessage());
        } catch (JSONException error) {
            return failure("O servidor retornou uma resposta de login inválida.");
        }

        try {
            token = login.getString("token");
            user = login.getJSONObject("usuario");
            JSONObject sync = api.synchronize(apiUrl, token);
            JSONObject syncUser = sync.getJSONObject("usuario");
            JSONObject data = sync.getJSONObject("dados");
            String syncedAt = sync.getString("sincronizado_em");
            store.saveCache(normalizedEmail, password, syncUser, data, syncedAt);
            user = syncUser;
            store.saveSession(user, token);
            return loginResult("online", user, syncResult(sync, "online", null));
        } catch (ApiClient.ApiException error) {
            if (error.getStatusCode() == 401) {
                token = null;
            }
            return loginAfterSyncFailure(normalizedEmail, error.getMessage());
        } catch (IOException error) {
            return loginAfterSyncFailure(normalizedEmail, error.getMessage());
        } catch (JSONException error) {
            return loginAfterSyncFailure(
                    normalizedEmail,
                    "O servidor retornou dados de sincronização inválidos."
            );
        }
    }

    @JavascriptInterface
    public synchronized String restaurar_sessao() {
        try {
            JSONObject session = store.loadSession();
            if (session == null) {
                return unauthenticated();
            }

            user = session.getJSONObject("usuario");
            token = session.isNull("token") ? null : session.getString("token");
            String email = user.optString("email").trim().toLowerCase(Locale.ROOT);
            if (email.isEmpty()) {
                return unauthenticated("A sessão salva não contém um e-mail válido.");
            }
            return restoredOffline(
                    email,
                    token == null
                            ? null
                            : "Dados locais carregados. Atualizando do servidor..."
            );
        } catch (IOException | JSONException error) {
            return failure("Não foi possível restaurar a sessão local: " + error.getMessage());
        }
    }

    @JavascriptInterface
    public void sincronizarAsync(int requestId) {
        if (requestId < 1) {
            callback.onResult(requestId, failure("Solicitação de sincronização inválida."));
            return;
        }

        try {
            executor.execute(() -> {
                final String result;
                try {
                    result = sincronizar();
                } catch (RuntimeException error) {
                    callback.onResult(
                            requestId,
                            failure("Não foi possível sincronizar: " + error.getMessage())
                    );
                    return;
                }
                callback.onResult(requestId, result);
            });
        } catch (RejectedExecutionException error) {
            callback.onResult(requestId, failure("A sincronização foi cancelada."));
        }
    }

    void close() {
        executor.shutdownNow();
    }

    @JavascriptInterface
    public synchronized String sincronizar() {
        if (user == null) {
            return failure("Nenhum usuário autenticado.");
        }

        if (token == null) {
            return cachedSync(user.optString("email"), null);
        }

        try {
            apiUrl = discovery.findServer();
            api.checkStatus(apiUrl);
            JSONObject sync = api.synchronize(apiUrl, token);
            JSONObject syncUser = sync.getJSONObject("usuario");
            JSONObject data = sync.getJSONObject("dados");
            store.updateCache(
                    syncUser.optString("email"),
                    syncUser,
                    data,
                    sync.getString("sincronizado_em")
            );
            user = syncUser;
            store.saveSession(user, token);
            return success(syncResult(sync, "online", null));
        } catch (ApiClient.ApiException error) {
            if (error.getStatusCode() == 401) {
                token = null;
                try {
                    store.saveSession(user, null);
                } catch (IOException storageError) {
                    return failure(storageError.getMessage());
                }
            }
            return cachedSync(user.optString("email"), error.getMessage());
        } catch (IOException error) {
            return cachedSync(user.optString("email"), error.getMessage());
        } catch (JSONException error) {
            return failure("O servidor retornou dados de sincronização inválidos.");
        }
    }

    @JavascriptInterface
    public synchronized String criar_usuario(String dadosJson) {
        return write("POST", "/api/v1/usuarios", dadosJson);
    }

    @JavascriptInterface
    public synchronized String editar_usuario(String id, String dadosJson) {
        return write("PUT", "/api/v1/usuarios/" + id, dadosJson);
    }

    @JavascriptInterface
    public synchronized String alternar_status_usuario(String id) {
        return write("POST", "/api/v1/usuarios/" + id + "/alternar-status", null);
    }

    @JavascriptInterface
    public synchronized String criar_apresentacao(String dadosJson) {
        return write("POST", "/api/v1/apresentacoes", dadosJson);
    }

    @JavascriptInterface
    public synchronized String criar_avaliacao(String apresentacaoId, String dadosJson) {
        return write(
                "POST",
                "/api/v1/apresentacoes/" + apresentacaoId + "/avaliacoes",
                dadosJson
        );
    }

    @JavascriptInterface
    public synchronized String publicar_avaliacao(String id) {
        return write("POST", "/api/v1/avaliacoes/" + id + "/publicar", null);
    }

    @JavascriptInterface
    public synchronized String logout() {
        try {
            store.clearSession();
        } catch (IOException error) {
            return failure(error.getMessage());
        }
        token = null;
        user = null;
        return "{\"sucesso\":true}";
    }

    private String loginOffline(String email, String password, String connectionError) {
        try {
            JSONObject cache = store.loadCacheForEmail(email);
            if (cache == null || !store.verifyPassword(cache, password)) {
                String message = connectionError == null || connectionError.isEmpty()
                        ? "Não foi possível encontrar o servidor na rede local."
                        : connectionError;
                return failure(
                        message + " Verifique se o computador está ligado, se ambos estão "
                                + "na mesma rede Wi-Fi e tente novamente. No primeiro acesso, "
                                + "é necessário conectar ao servidor; o acesso offline só fica "
                                + "disponível após uma sincronização."
                );
            }

            user = cache.getJSONObject("usuario");
            token = null;
            store.saveSession(user, null);
            return loginResult(
                    "offline",
                    user,
                    cachedSyncResult(cache, "Você está utilizando os dados da última sincronização.")
            );
        } catch (IOException | JSONException error) {
            return failure(error.getMessage());
        }
    }

    private String loginAfterSyncFailure(String email, String connectionError) {
        try {
            JSONObject cache = store.loadCacheForEmail(email);
            if (cache != null) {
                user = cache.getJSONObject("usuario");
                store.saveSession(user, token);
                String aviso = "Não foi possível atualizar. Exibindo os últimos dados sincronizados.";
                if (connectionError != null && !connectionError.isEmpty()) {
                    aviso += " " + connectionError;
                }
                return loginResult("offline", user, cachedSyncResult(cache, aviso));
            }

            if (user != null && token != null) {
                store.saveSession(user, token);
            }
            String aviso = connectionError == null || connectionError.isEmpty()
                    ? "A autenticação foi concluída, mas os dados ainda não foram sincronizados."
                    : "A autenticação foi concluída, mas a sincronização falhou: "
                            + connectionError;
            return loginResult(
                    "online",
                    user,
                    failedSync(aviso)
            );
        } catch (IOException | JSONException error) {
            token = null;
            return failure(error.getMessage());
        }
    }

    private String cachedSync(String email, String connectionError) {
        try {
            JSONObject cache = store.loadCacheForEmail(email);
            if (cache == null) {
                return failure(connectionError == null
                        ? "Não existem dados sincronizados para esta conta."
                        : connectionError);
            }

            String aviso = connectionError == null
                    ? "Você está utilizando os dados da última sincronização."
                    : "Não foi possível atualizar. Exibindo os últimos dados sincronizados.";
            return success(cachedSyncResult(cache, aviso));
        } catch (IOException | JSONException error) {
            return failure(error.getMessage());
        }
    }

    private String restoredOffline(String email, String aviso) {
        try {
            JSONObject cache = store.loadCacheForEmail(email);
            if (cache == null) {
                return unauthenticated(
                        aviso == null
                                ? "Não existem dados locais para restaurar esta sessão."
                                : aviso
                );
            }

            user = cache.getJSONObject("usuario");
            if (aviso == null || aviso.isEmpty()) {
                aviso = "Você está utilizando os dados da última sincronização.";
            }
            return loginResult(
                    "offline",
                    user,
                    cachedSyncResult(cache, aviso)
            );
        } catch (IOException | JSONException error) {
            return failure("Não foi possível abrir os dados locais: " + error.getMessage());
        }
    }

    private String write(String method, String path, String dataJson) {
        if (user == null || token == null) {
            return failureWithOffline(
                    "Esta operação não está disponível no modo offline."
            );
        }

        try {
            JSONObject data = dataJson == null ? null : new JSONObject(dataJson);
            JSONObject result = api.requestApi(apiUrl, path, method, data, token);
            return success(result);
        } catch (ApiClient.ApiException error) {
            if (error.getStatusCode() == 401) {
                token = null;
                try {
                    store.saveSession(user, null);
                } catch (IOException storageError) {
                    return failure(storageError.getMessage());
                }
            }
            return failure(error.getMessage());
        } catch (IOException error) {
            return failureWithOffline(
                    "O servidor está indisponível. A operação não foi enviada."
            );
        } catch (JSONException | IllegalArgumentException error) {
            return failure(error.getMessage());
        }
    }

    private JSONObject syncResult(JSONObject sync, String mode, String aviso)
            throws JSONException {
        JSONObject result = new JSONObject();
        result.put("sucesso", true);
        result.put("modo", mode);
        result.put("pode_sincronizar", token != null);
        result.put("sincronizado_em", sync.getString("sincronizado_em"));
        result.put("dados", sync.getJSONObject("dados"));
        if (aviso != null) {
            result.put("aviso", aviso);
        }
        return result;
    }

    private JSONObject cachedSyncResult(JSONObject cache, String aviso) throws JSONException {
        JSONObject result = new JSONObject();
        result.put("sucesso", true);
        result.put("modo", "offline");
        result.put("pode_sincronizar", token != null);
        result.put("aviso", aviso);
        result.put("sincronizado_em", cache.getString("sincronizado_em"));
        result.put("dados", cache.getJSONObject("dados"));
        return result;
    }

    private JSONObject failedSync(String message) throws JSONException {
        JSONObject result = new JSONObject();
        result.put("sucesso", false);
        result.put("modo", "sem_cache");
        result.put("pode_sincronizar", token != null);
        result.put("erro", message);
        return result;
    }

    private String loginResult(String mode, JSONObject usuario, JSONObject sync)
            throws JSONException {
        JSONObject profile = new JSONObject();
        profile.put("id", usuario.opt("id"));
        profile.put("nome", usuario.optString("nome", "Usuário"));
        profile.put("perfil", usuario.optString("perfil", ""));

        JSONObject result = new JSONObject();
        result.put("sucesso", true);
        result.put("autenticado", true);
        result.put("modo", mode);
        result.put("usuario", profile);
        result.put("sincronizacao", sync);
        return result.toString();
    }

    private String unauthenticated() {
        return unauthenticated(null);
    }

    private String unauthenticated(String message) {
        JSONObject result = new JSONObject();
        try {
            result.put("sucesso", true);
            result.put("autenticado", false);
            if (message != null && !message.isEmpty()) {
                result.put("erro", message);
            }
            return result.toString();
        } catch (JSONException error) {
            return failure("Não foi possível restaurar a sessão local.");
        }
    }

    private String success(JSONObject value) throws JSONException {
        value.put("sucesso", true);
        return value.toString();
    }

    private String failure(String message) {
        JSONObject result = new JSONObject();
        try {
            result.put(
                    "sucesso",
                    false
            );
            result.put(
                    "erro",
                    message == null || message.isEmpty()
                            ? "Não foi possível concluir a operação."
                            : message
            );
            return result.toString();
        } catch (JSONException error) {
            return "{\"sucesso\":false,\"erro\":\"Não foi possível concluir a operação.\"}";
        }
    }

    private String failureWithOffline(String message) {
        JSONObject result = new JSONObject();
        try {
            result.put("sucesso", false);
            result.put("offline", true);
            result.put("erro", message);
            return result.toString();
        } catch (JSONException error) {
            return "{\"sucesso\":false,\"offline\":true,\"erro\":\"Não foi possível concluir a operação.\"}";
        }
    }
}
